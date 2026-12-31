#!/bin/bash
set -euo pipefail
umask 077
python -c 'from track_d2.custody_run import *; active(); runtime(); private(Z/"build")'
for f in Surface Types Prefix Graph; do
    lean -c "$Z/build/$f.c" "track_d2/custody/$f.lean"
    leanc -rdynamic -O2 -o "$Z/build/$f" "$Z/build/$f.c"
done
g++ -std=c++17 -O3 -Wall -Wextra -Werror -fPIC -shared track_d2/custody/overlap.cpp -o "$Z/build/overlap.so"
