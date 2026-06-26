#!/bin/dash

# Demo arithmetic expansion and while loop

count=1
limit=5

echo "Counting from $count to $limit"

while test $count -le $limit
do
    echo "Count = $count"
    count=$((count + 1))
done

a=7
b=3

sum=$((a + b))
product=$((a * b))

echo "Sum: $sum"
echo "Product: $product"