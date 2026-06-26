#!/bin/dash

# Demo if statements and test conditions

file="demo01.sh"
directory="."

if test -f "$file"
then
    echo "$file is a file"
else
    echo "$file not a file"
fi

if test -d "$directory"
then
    echo "$directory is a directory"
else
    echo "$directory not a directory"
fi

if test "$1" = "hello"
then
    echo "True"
else
    echo "False"
fi

if test $# -gt 1
then
    echo "More than one argument"
else
    echo "Zero or one argument"
fi