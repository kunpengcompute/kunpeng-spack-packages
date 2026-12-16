#!/bin/bash
if [ -f VERSION ]; then
	cat VERSION
else
	echo "2.2.1"
fi
