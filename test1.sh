#!/bin/dash

# Demo variables, echo, and command line arguments

name="bob"
age="20"
message="Hi everyone"

echo "Student: $bob"
echo "Age: $age"
echo "Number of arguments: $#"
echo "All arguments: $@"
echo "First argument: $1"
echo "Second argument: $2"
echo "$message"
echo -n "Done"
echo