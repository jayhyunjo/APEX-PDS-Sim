#!/bin/bash
# Rebuild and open the interactive visualizer.
# `make` handles the per-host build directory and the `install` symlink,
# so there is no `cd build` / `sudo make install` to do by hand.
set -e
make
source install/bin/apexpds.sh
apexpds --vis vis.mac
