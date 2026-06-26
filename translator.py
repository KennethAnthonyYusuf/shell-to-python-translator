# Kenneth Anthony Yusuf

import sys
import re

path = sys.argv[1]

with open(path) as f:
    lines = f.readlines()

def split_comment_outside_quotes(line):
    """
    Split line into code and comment.

    Only treats # as a comment if it is outside quotes
    """
    in_single = False
    in_double = False

    for i, char in enumerate(line):
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif char == "#" and not in_single and not in_double:
            if i == 0 or line[i - 1].isspace():
                return line[:i].rstrip(), line[i:]

    return line, None

def shell_split(line):
    """
    Split a shell line into words.

    Keeps quoted strings together.
    Handles:
    - "double quotes"
    - 'single quotes'
    - normal words

    Returns a list of words.
    """
    return re.findall(r'"[^"]*"|\'[^\']*\'|\S+', line)

def translate_condition(condition):
    """
    Convert a shell condition into python.

    Handles:
    - $(command)
    - variables like $x
    - normal commands

    Return a python condition string.
    """
    placeholders = {}

    while "$(" in condition:
        start = condition.rfind("$(")
        end = condition.find(")", start)

        inner = condition[start + 2:end]
        words = inner.split()

        args = []
        for word in words:
            args.append(repr(word))

        command = "[" + ", ".join(args) + "]"
        expr = f"subprocess.run({command}, capture_output=True, text=True).stdout.strip()"

        placeholder = f"__CMD_SUB_{len(placeholders)}__"
        placeholders[placeholder] = expr

        condition = condition[:start] + placeholder + condition[end + 1:]

    words = condition.split()
    args = []

    for word in words:
        if word in placeholders:
            args.append(placeholders[word])
        else:
            arg_flag, arg_result = translate_argument_raw(word)

            if arg_flag:
                args.append(arg_result)
            elif word.startswith("$"):
                args.append(word[1:])
            elif word.startswith('"') and word.endswith('"'):
                args.append(repr(word[1:-1]))
            else:
                args.append(repr(word))

    command = "[" + ", ".join(args) + "]"
    return f"subprocess.run({command}).returncode == 0"

def translate_logic(condition):
    """
    Convert shell logic into python.

    Handles:
    - &&
    - ||
    - test

    Returns a python condition string.
    """
    parts = re.split(r"(\&\&|\|\|)", condition)

    result = []

    for part in parts:
        part = part.strip()

        if part == "&&":
            result.append("and")
        elif part == "||":
            result.append("or")
        else:
            part = clean_test_condition(part)

            if part.startswith("test "):
                part = translate_test(part)
            else:
                words = part.split()

                args = []
                for w in words:
                    arg_flag, arg_result = translate_argument_raw(w)
                    if arg_flag:
                        args.append(arg_result)
                    elif w.startswith("$"):
                        args.append(w[1:])
                    else:
                        args.append(repr(w))

                command = "[" + ", ".join(args) + "]"
                part = f"subprocess.run({command}).returncode == 0"

            result.append(part)

    return " ".join(result)

def split_redirection(line):
    """
    Split a command and its redirection.

    Handles:
    - >
    - >>
    - <

    Returns command, output file, mode, input file
    """
    words = line.split()
    stdout = None
    mode = None
    stdin = None
    clean = []

    i = 0
    while i < len(words):
        if words[i].startswith(">>") and len(words[i]) > 2:
            stdout = words[i][2:]
            mode = "a"
        elif words[i] == ">>":
            stdout = words[i + 1]
            mode = "a"
            i += 1
        elif words[i].startswith(">") and len(words[i]) > 1:
            stdout = words[i][1:]
            mode = "w"
        elif words[i] == ">":
            stdout = words[i + 1]
            mode = "w"
            i += 1
        elif words[i].startswith("<") and len(words[i]) > 1:
            stdin = words[i][1:]
        elif words[i] == "<":
            stdin = words[i + 1]
            i += 1
        else:
            clean.append(words[i])
        i += 1

    return " ".join(clean), stdout, mode, stdin

def translate_arithmetic(content):
    """
    Convert $(()) into Python math.

    Handle:
    $((x + 1)) into int(x) + 1

    Returns True/False and result
    """
    matches = re.findall(r"\$\(\((.*?)\)\)", content)

    if not matches:
        return False, content

    for expr in matches:
        original = expr
        expr = expr.strip()
        expr = re.sub(r"\$?([A-Za-z_]\w*)", r"int(\1)", expr)
        content = content.replace(f"$(({original}))", expr)

    return True, content

def translate_dollar(content):
    """
    Converts $() into subprocess output.

    Handle: 
    - $(command) inside strings.

    Returns True/False and result
    """
    pattern = r"\$\(([^()]*)\)"
    placeholders = {}
    count = 0

    while re.search(pattern, content):
        match = re.search(pattern, content)
        inner = match.group(1).strip()

        words = inner.split()
        args = []

        for word in words:
            if word in placeholders:
                args.append(placeholders[word])
            elif word.startswith("$"):
                args.append(word[1:])
            else:
                args.append(repr(word))

        command = "[" + ", ".join(args) + "]"
        expr = f"subprocess.run({command}, capture_output=True, text=True).stdout.strip()"

        placeholder = f"__CMD_SUB_{count}__"
        placeholders[placeholder] = expr

        content = content[:match.start()] + placeholder + content[match.end():]
        count += 1

    if not placeholders:
        return False, content

    for placeholder, expr in placeholders.items():
        content = content.replace(placeholder, "{" + expr + "}")

    return True, content

def translate_var_case(word):
    """
    Handle variable used in case

    Removes $ if it exists

    Returns a python value
    """
    if (word.startswith('"') and word.endswith('"')) or (word.startswith("'") and word.endswith("'")):
        word = word[1:-1]

    arg_flag, arg_result = translate_argument_raw(word)
    if arg_flag:
        return arg_result

    if word.startswith("${") and word.endswith("}"):
        return word[2:-1]

    if word.startswith("$"):
        return word[1:]

    return repr(word)

def translate_case_pattern(pattern, var_case):
    """
    Convert a case pattern into python

    Uses fnmatch to match patterns

    Returns an if/elif/else line
    """
    pattern = pattern[:-1]

    if pattern == "*":
        return "else:"

    conditions = pattern.split("|")
    checks = []

    for condition in conditions:
        checks.append(f"fnmatch.fnmatch(str({var_case}), {repr(condition)})")

    return "if " + " or ".join(checks) + ":"

def clean_test_condition(condition):
    """
    Clean [] into test format

    Handle:
    [ x = y ] into test x = y

    Returns cleaned condition
    """
    if condition.startswith("[ ") and condition.endswith(" ]"):
        condition = "test " + condition[2:-2].strip()

    return condition

def translate_backticks_raw(content):
    """
    Handle `command`.

    Returns True/False and result
    """
    matches = re.findall(r"`([^`]+)`", content)

    if not matches:
        return False, content

    for cmd in matches:
        words = cmd.split()

        args = []
        for w in words:
            if w.startswith("$"):
                args.append(w[1:])
            else:
                args.append(repr(w))

        command = "[" + ", ".join(args) + "]"

        replacement = f"subprocess.run({command}, capture_output=True, text=True).stdout.strip()"

        content = content.replace(f"`{cmd}`", replacement)

    return True, content

def translate_backticks(content):
    """
    Handle `command`.

    Returns True/False and result
    """
    matches = re.findall(r"`([^`]+)`", content)

    if not matches:
        return False, content

    for cmd in matches:
        words = cmd.split()

        args = []
        for w in words:
            if w.startswith("$"):
                args.append(w[1:])
            else:
                args.append(repr(w))

        command = "[" + ", ".join(args) + "]"

        replacement = f"{{subprocess.run({command}, capture_output=True, text=True).stdout.strip()}}"

        content = content.replace(f"`{cmd}`", replacement)

    return True, content

def test_word(word):
    """
    Process a word inside test

    Handles:
    - removing quotes
    - variables like $x

    Returns a python value.
    """
    if (word.startswith('"') and word.endswith('"')) or (word.startswith("'") and word.endswith("'")):
        word = word[1:-1]

    arg_flag, arg_result = translate_argument_raw(word)
    if arg_flag:
        return arg_result

    if word.startswith("$"):
        return word[1:]

    return repr(word)

def translate_test(line):
    """
    Convert test command into python.

    Handles:
    - file checks such as -f, -d
    - comparisons such as =, -gt

    Returns a python condition string.
    """
    parts = shell_split(line)

    if parts[0] == "test":
        parts = parts[1:]

    if len(parts) == 2:
        op = parts[0]
        value = test_word(parts[1])

        if op == "-d":
            return f"os.path.isdir({value})"
        if op == "-f":
            return f"os.path.isfile({value})"
        if op == "-e":
            return f"os.path.exists({value})"
        if op == "-r":
            return f"os.access({value}, os.R_OK)"
        if op == "-w":
            return f"os.access({value}, os.W_OK)"
        if op == "-x":
            return f"os.access({value}, os.X_OK)"
        if op == "-z":
            return f"len(str({value})) == 0"
        if op == "-n":
            return f"len(str({value})) != 0"

    if len(parts) == 3:
        left = test_word(parts[0])
        op = parts[1]
        right = test_word(parts[2])

        operators = {"=": "==", "!=": "!=", "-eq": "==", "-ne": "!=", "-gt": ">", "-ge": ">=", "-lt": "<", "-le": "<="}

        if op in ["-eq", "-ne", "-gt", "-ge", "-lt", "-le"]:
            return f"int({left}) {operators[op]} int({right})"

        if op in operators:
            return f"{left} {operators[op]} {right}"

    return "False"

def variable_check(variable):
    """
    Check if the variable name is a function name in python.

    Handles:
    - print = test

    Return the adjusted variable name.
    """
    function = ["pass", "for", "if", "else", "while", "print", "len", "str", "int"]

    if variable in function:
        return variable + "_var"

    return variable

def translate_argument(content):
    """
    Convert shell arguments.

    Handles:
    - $1, $2
    - $@
    - $#

    Returns True/False and result
    """
    arguments = re.findall(r"\$#|\$@|\$[0-9]|\$\{[0-9]+\}", content)

    if not arguments:
        return False, content

    for argument in arguments:
        if argument == "$#":
            content = content.replace(argument, "{len(sys.argv) - 1}")

        elif argument == "$@":
            content = content.replace(argument, "{' '.join(sys.argv[1:])}")

        elif argument.startswith("${"):
            number = argument[2:-1]
            content = content.replace(argument, f"{{sys.argv[{number}]}}")

        else:
            number = argument[1:]
            content = content.replace(argument, f"{{sys.argv[{number}]}}")

    return True, content

def translate_argument_raw(content):
    """
    Convert shell arguments.

    Handles:
    - $1, $2
    - $@
    - $#

    Returns True/False and result
    """
    arguments = re.findall(r"\$#|\$@|\$[0-9]|\$\{[0-9]+\}", content)

    if not arguments:
        return False, content

    for argument in arguments:
        if argument == "$#":
            content = content.replace(argument, "len(sys.argv) - 1")

        elif argument == "$@":
            content = content.replace(argument, "' '.join(sys.argv[1:])")

        elif argument.startswith("${"):
            number = argument[2:-1]
            content = content.replace(argument, f"sys.argv[{number}]")

        else:
            number = argument[1:]
            content = content.replace(argument, f"sys.argv[{number}]")

    return True, content


def dollar_operator(content):
    """
    Check if the string is accessing the value of other variable.

    Handles:
    - $var

    Return the string format for accessing other variable in python.
    """
    if "$" not in content:
        return False, content

    var = re.findall(r"\\?\$\{?[A-Za-z_]\w*\}?", content)
    con = False

    for word in var:
        if word.startswith("\\"):
            continue
        elif word.startswith("${") and word.endswith("}"):
            new_word = "{" + word[2:-1] + "}"
        else:
            new_word = "{" + word[1:] + "}"

        content = content.replace(word, new_word)
        con = True

    return con, content

def translate_glob(content):
    """
    Handle glob patterns such as *, ?, [].

    Returns True/False and result
    """
    matches = list(re.finditer(r"\S*[\?\*]\S*|\S*\[[^\]\s]+\]\S*", content))

    if not matches:
        return False, content

    parts = []
    last = 0

    for match in matches:
        start, end = match.span()
        word = match.group()

        if start > last:
            parts.append(f'"{content[last:start]}"')

        parts.append(f'(" ".join(sorted(glob.glob("{word}"))) or "{word}")')
        last = end

    if last < len(content):
        parts.append(f'"{content[last:]}"')

    return True, " + ".join(parts)

def translate_comment(line):
    """
    Convert echo comment into python

    Return comment
    """
    comment = line.split(" #")
    return comment

def translate_echo(line):
    """
    Convert echo into print().

    Handles:
    - quotes
    - variables ($x)
    - $(command)
    - backticks
    - glob (*)
    - -n option

    Returns a print() line
    """
    if line == "echo":
        return "print()"

    parts = line.split(maxsplit=2)
    no_newline = False

    if len(parts) > 1 and parts[1] == "-n":
        no_newline = True
        content = parts[2] if len(parts) > 2 else ""
    else:
        content = line[5:]

    quoted = False

    if content.startswith("'") and content.endswith("'"):
        content = content[1:-1]
        result = f"print({repr(content)})"
    else:
        if content.startswith('"') and content.endswith('"'):
            quoted = True
            content = content[1:-1]
        else:
            content = " ".join(content.split())

        arith_flag, arith_result = translate_arithmetic(content)
        if arith_flag:
            content = arith_result

        if arith_flag:
            result = f"print({content})"
        else:
            dollar_flag, dollar_result = dollar_operator(content)
            if dollar_flag:
                content = dollar_result

            dp_flag, dp_result = translate_dollar(content)
            if dp_flag:
                return f'print(f"{dp_result}")'

            bt_flag, bt_result = translate_backticks(content)
            if bt_flag:
                result = f'print(f"{bt_result}")'
            else:
                if quoted:
                    glob_flag = False
                    glob_result = content
                else:
                    glob_flag, glob_result = translate_glob(content)

                content = glob_result

                arg_flag, arg_result = translate_argument(content)
                if arg_flag:
                    result = f'print(f"{arg_result}")'
                elif dollar_flag:
                    result = f'print(f"{content}")'
                elif glob_flag:
                    result = f"print({content})"
                else:
                    result = f"print({repr(content)})"

    if no_newline:
        return result[:-1] + ', end="")'

    return result

def translate_assign(line):
    """
    Convert variable assignment.

    Handles:
    - strings
    - variables
    - math
    - command substitution
    - glob

    Returns a Python assignment
    """
    content = line.split("=", 1)
    variable = variable_check(content[0])
    value = content[1]

    if value.startswith("'") and value.endswith("'"):
        return f"{variable} = {repr(value[1:-1])}"

    quoted = False

    if value.startswith('"') and value.endswith('"'):
        quoted = True
        value = value[1:-1]

    arith_flag, arith_result = translate_arithmetic(value)
    if arith_flag:
        value = arith_result
        return f"{variable} = {value}"

    dp_flag, dp_result = translate_dollar(value)
    if dp_flag:
        if dp_result.startswith("{") and dp_result.endswith("}"):
            return f"{variable} = {dp_result[1:-1]}"
        return f"{variable} = f\"{dp_result}\""

    bt_flag, bt_result = translate_backticks_raw(value)
    if bt_flag:
        return f"{variable} = {bt_result}"

    dollar_flag, dollar_result = dollar_operator(value)

    if dollar_flag:
        value = f'f"{dollar_result}"'
    else:
        value = dollar_result

    if quoted:
        glob_flag = False
        glob_result = value
    else:
        glob_flag, glob_result = translate_glob(value)

    value = glob_result

    arg_flag, arg_result = translate_argument_raw(value)
    if arg_flag:
        value = arg_result

    if not glob_flag and not dollar_flag and not arg_flag:
        value = repr(value)

    return f"{variable} = {value}"

def translate_for(line):
    """
    Convert for loops.

    Handles:
    - list of words
    - numbers
    - glob patterns

    Returns a Python for loop line
    """
    parts = line.split()
    var = parts[1]

    values = line.split("in", 1)[1].strip()
    words = values.split()

    def is_glob(word):
        return any(c in word for c in "*?[]")

    if any(is_glob(w) for w in words):
        glob_word = next(w for w in words if is_glob(w))
        py_expr = f"sorted(glob.glob(\"{glob_word}\"))"
    else:
        py_expr = "[" + ", ".join(f'"{w}"' for w in words) + "]"

    return f"for {var} in {py_expr}:"

python_code = []
python_import = []
tab = 0
ignore = [""]
builtins = {"echo", "cd", "exit", "read", "test"}
var_case = None
first_case = True
pattern_case = False

# Iterates through each line and print the python translation.
for line in lines:
    whitespace = re.match(r"\s+", line)
    line_whitespace = ""
    if whitespace:
        line_whitespace = whitespace.group(0)

    line = line.strip()
    words = line.split()
    
    # Handle shebang
    if line == "#!/bin/dash" and "#!/usr/bin/python3 -u" not in python_import:
        python_import.insert(0, "#!/usr/bin/python3 -u")
        continue

    # Handle backtick
    if "`" in line:
        if "import subprocess" not in python_import:
            python_import.append("import subprocess")

    # Handle globbing
    is_case_pattern = var_case is not None or line.endswith(")")

    if "$((" not in line and not is_case_pattern:
        glob_words = re.findall(r"\S*[\?\*]\S*|\S*\[[^\]\s]+\]\S*", line)

        if glob_words:
            if "import glob" not in python_import:
                python_import.append("import glob")

    # Handle argument
    arguments = re.findall(r"\$#|\$@|\$[0-9]{1}|\$\{[0-9]+\}", line)
    if arguments:
        if "import sys" not in python_import:
            python_import.append("import sys")

    # Handle $(
    if re.search(r"\$\([^()]", line):
        if "import subprocess" not in python_import:
            python_import.append("import subprocess")

    # Handle case
    if line.startswith("case "):
        if "import fnmatch" not in python_import:
            python_import.append("import fnmatch")

    # Add vertical whitespace.
    if line in ignore:
        python_code.append("")
        continue

    # Handle comment
    code_part, comment_part = split_comment_outside_quotes(line)

    if comment_part is not None:
        if code_part == "":
            python_code.append(comment_part)
            continue
        else:
            line = code_part

    # Handle then/do
    if line == "then" or line == "do":
        continue

    # Handle done/fi
    if line == "done" or line == "fi":
        tab -= 1
        continue

    # Handle else
    if line == "else":
        tab -= 1
        python_code.append("    " * tab + "else:")
        tab += 1
        continue

    # Handle elif
    if line.startswith("elif "):
        tab -= 1

        condition = line[5:].strip()
        condition = clean_test_condition(condition)

        if condition.startswith("test "):
            condition = translate_test(condition)

        if "import os" not in python_import:
            python_import.append("import os")

        python_code.append("    " * tab + f"elif {condition}:")
        tab += 1
        continue

    # Handle for loop
    if line.startswith("for "):
        python_code.append("    " * tab + translate_for(line))
        tab += 1
        continue

    # Handle if
    if line.startswith("if "):
        condition = line[3:].strip()
        condition = clean_test_condition(condition)

        if "&&" in condition or "||" in condition:
            condition = translate_logic(condition)
        elif condition.startswith("test "):
            condition = translate_test(condition)
        else:
            condition = translate_condition(condition)
            if "import subprocess" not in python_import:
                python_import.append("import subprocess")

        if "os." in condition and "import os" not in python_import:
            python_import.append("import os")

        python_code.append("    " * tab + f"if {condition}:")
        tab += 1
        continue

    # Handle while
    if line.startswith("while "):
        condition = line[6:].strip()
        condition = clean_test_condition(condition)

        if "&&" in condition or "||" in condition:
            condition = translate_logic(condition)
        elif condition.startswith("test "):
            condition = translate_test(condition)
        else:
            condition = translate_condition(condition)
            if "import subprocess" not in python_import:
                python_import.append("import subprocess")

        if "os." in condition and "import os" not in python_import:
            python_import.append("import os")

        python_code.append("    " * tab + f"while {condition}:")
        tab += 1
        continue

    # Handle assign =
    if re.match(r"^\w+=.*", line):
        python_code.append("    " * tab + translate_assign(line))
        continue

    # Handle echo
    if line.startswith("echo ") or line == "echo":
        if ">" in line or "<" in line:
            clean_line, stdout, mode, stdin = split_redirection(line)
        else:
            clean_line = line
            stdout = None
            mode = None
            stdin = None

        result = translate_echo(clean_line)

        if stdout:
            result = result[:-1] + f', file=open({repr(stdout)}, "{mode}"))'

        if comment_part is not None:
            result += " " + comment_part

        python_code.append("    " * tab + result)
        continue

    # Handle exit
    if line.startswith("exit ") or line == "exit":
        if "import sys" not in python_import:
            python_import.append("import sys")
        match = re.search(r"\d+", line)

        if match:
            python_code.append("    " * tab + f"sys.exit({match.group()})")
        else:
            python_code.append("    " * tab + "sys.exit()")
        continue

    # Handle cd
    if line.startswith("cd ") or line == "cd":
        if "import os" not in python_import:
            python_import.append("import os")
        parts = line.split(" ", 1)
        if len(parts) > 1:
            python_code.append("    " * tab + f'os.chdir("{parts[1]}")')
        else:
            python_code.append("    " * tab + 'os.chdir(os.path.expanduser("~"))')
        continue

    # Handle read
    if line.startswith("read "):
        parts = line.split(" ", 1)
        python_code.append("    " * tab + f"{parts[1]} = input()")
        continue

    # Handle case start
    if line.startswith("case "):
        parts = line.split()
        var_case = translate_var_case(parts[1])
        first_case = True
        continue

    # Handle case end
    if line == "esac":
        var_case = None
        first_case = True
        continue

    # Handle case break
    if line == ";;":
        if pattern_case:
            tab -= 1
            pattern_case = False
        continue

    # Handle case pattern
    if var_case is not None and line.endswith(")"):
        if pattern_case:
            tab -= 1

        translated = translate_case_pattern(line, var_case)

        if translated.startswith("if "):
            if not first_case:
                translated = "el" + translated
            first_case = False

        python_code.append("    " * tab + translated)
        tab += 1
        pattern_case = True
        continue

    # Handle external commands
    if words[0] not in builtins:
        if "import subprocess" not in python_import:
            python_import.append("import subprocess")

        clean_line, stdout, mode, stdin = split_redirection(line)
        words = clean_line.split()

        for i in range(len(words)):
            arg_flag, arg_result = translate_argument_raw(words[i])

            if arg_flag:
                words[i] = arg_result
            elif words[i].startswith('"') and words[i].endswith('"'):
                word = words[i][1:-1]
                if word.startswith("$"):
                    words[i] = word[1:]
                else:
                    words[i] = repr(word)
            elif words[i].startswith("$"):
                words[i] = words[i][1:]
            else:
                words[i] = repr(words[i])

        command = "[" + ", ".join(words) + "]"

        extra = ""

        if stdout:
            extra += f', stdout=open({repr(stdout)}, "{mode}")'
        if stdin:
            extra += f', stdin=open({repr(stdin)}, "r")'

        python_code.append("    " * tab + f"subprocess.run({command}{extra})")


# Print the translated python import code.
for code in python_import:
    print(code)

# Print the translated python code.
for code in python_code:
    print(code)
