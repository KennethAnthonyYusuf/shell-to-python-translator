#!/bin/dash

# Test single quote should not expand variable and double quote remove glob and keep space.

x=world
echo "Hello  *.? $x"
echo '$x'