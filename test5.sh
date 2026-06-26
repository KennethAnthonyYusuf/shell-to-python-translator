#!/bin/dash

# Demo case statements, command substitution, and external commands

user=$(whoami)
echo "Current user: $user"

today=$(date)
echo "Date: $today"

option=$1

case "$option" in
    start)
        echo "Starting program"
        ;;
    stop)
        echo "Stopping program"
        ;;
    restart)
        echo "Restarting program"
        ;;
    *)
        echo "Unknown option"
        ;;
esac

echo "Listing current directory:"
ls