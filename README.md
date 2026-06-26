# Shell to Python Translator

A source-to-source translator written in Python that converts a subset of POSIX shell scripts into equivalent Python code.

---

## Key Highlights

- Implemented a **shell-to-Python translator**
- Converts common shell syntax into equivalent Python code
- Supports variables, loops, conditionals, command substitution, globbing, and file redirection
- Uses regular expressions and parsing techniques to process shell scripts
- Demonstrates strong understanding of **parsing, text processing, language translation, and Python programming**

---

## Overview

This project translates a subset of POSIX shell scripts into Python.

Instead of executing shell scripts directly, the translator reads the input shell script, analyses its syntax, and generates equivalent Python code.

The translator supports common shell scripting features including variables, loops, conditionals, command substitution, file tests, globbing, redirection, and execution of external commands.

---

## Technologies Used

- **Language:** Python
- **Libraries:** `sys`, `re`, `subprocess`, `os`, `glob`, `fnmatch`
- **Concepts:** Parsing, Regular Expressions, Source-to-Source Translation, Command-Line Tools

---

## How to Run

Clone the repository:

```bash
git clone https://github.com/KennethAnthonyYusuf/shell-to-python-translator.git
cd shell-to-python-translator
```

```bash
python3 translator.py test1.sh
```

Example:

```bash
python3 translator.py example.sh
```

Save the translated program:

```bash
python3 translator.py example.sh > output.py
```

Run the translated Python program:

```bash
python3 output.py
```

---

## Supported Features

| Shell Feature | Python Translation |
|---------------|--------------------|
| `echo` | `print()` |
| Variable assignment | Python variables |
| `$1`, `$2`, `$@`, `$#` | `sys.argv` |
| `if`, `elif`, `else` | Python conditionals |
| `while` loops | Python `while` loops |
| `for` loops | Python `for` loops |
| `test` / `[ ]` | Python boolean expressions |
| Command substitution `$( )` | `subprocess.run()` |
| Backticks `` `command` `` | `subprocess.run()` |
| File tests (`-f`, `-d`, etc.) | `os.path` functions |
| Globbing (`*`, `?`, `[]`) | `glob.glob()` |
| Input / Output redirection | Python file I/O |
| External commands | `subprocess.run()` |

---

## Example

### Input Shell Script

```sh
#!/bin/dash

name="Kenneth"

echo "Hello $name"

for file in *.txt
do
    echo $file
done
```

### Generated Python Code

```python
#!/usr/bin/python3 -u

import glob

name = "Kenneth"

print(f"Hello {name}")

for file in sorted(glob.glob("*.txt")):
    print(f"{file}")
```

---

## Technical Insights

### Source-to-Source Translation

Rather than interpreting shell scripts, the program translates shell syntax into equivalent Python code.

### Parsing

The translator analyses shell statements and converts them into appropriate Python constructs while preserving program behaviour.

### Regular Expressions

Regular expressions are used extensively to recognise shell syntax such as variables, command substitution, glob patterns, comments, and positional arguments.

### Command Execution

External shell commands are translated into Python `subprocess.run()` calls.

### Automatic Import Management

The translator automatically includes only the Python modules required by the translated program.

### Code Generation

The program generates well-indented Python code while maintaining nested control structures such as loops, conditionals, and case statements.

---

## Why This Project Matters

This project demonstrates the ability to:

- implement a source-to-source programming language translator
- parse and transform structured programming language syntax
- apply regular expressions to real-world language processing
- generate valid Python code automatically
- work with command-line tools and external processes
- design a modular and maintainable Python application

---

## Author

**Kenneth Anthony Yusuf**