#!/bin/dash

# Demo for loops and glob patterns

echo "Shell scripts in this directory:"

for file in *.sh
do
    echo "Shell script: $file"
done

echo "Text files in this directory:"

for file in *.txt
do
    echo "Text file: $file"
done

echo "Fixed list loop:"

for number in 1 2 3
do
    echo "Number: $number"
done