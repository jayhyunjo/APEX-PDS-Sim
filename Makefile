# Build and install directories are per-host.  /home is shared over NFS
# between aswork and wcgpu1, but a CMake cache bakes in absolute paths to
# ROOT, Geant4 and the system libraries, and those differ per machine --
# so a single `build/` gets silently corrupted by whichever host
# configured it last, and the resulting binary links that host's
# libraries.  `install` is symlinked to the current host's tree so
# `source install/bin/apexpds.sh` keeps working unchanged.
# To reuse an existing tree instead:  make build_directory=build
# Pin the system toolchain by absolute path.  A conda/miniforge c++ earlier
# on PATH has a libstdc++ with an unresolved dladdr@GLIBC_2.2.5 and fails
# CMake's compiler test; ratpac-two was itself built with /usr/bin/c++, so
# matching it is also what keeps the ABI consistent.  These are deliberately
# NOT called CXX/CC: make predefines those ("g++", "cc"), and a predefined
# variable has origin `default`, which `?=` will not overwrite -- the pin
# would silently do nothing and the bare names would resolve through PATH.
# Override on a host where the system compiler lives elsewhere:
#   make cxx_compiler=/path/to/c++ cc_compiler=/path/to/cc
cxx_compiler ?= /usr/bin/c++
cc_compiler  ?= /usr/bin/cc

# Pin ROOT for the same reason.  A conda root-config can sit earlier on PATH
# and CMake will happily configure against that ROOT (6.38), but libRATPAC.so
# needs the 6.30 symbols it was built against -- the mismatch surfaces only at
# link time, as a wall of undefined references to TF1/TChain/Minuit2.  So ask
# ratpac-two's own CMakeCache which ROOT it used: that is the ABI-correct
# answer on any host, by construction.  CMakeLists.txt switches find_package
# to NO_DEFAULT_PATH whenever ROOT_DIR is set, so PATH stops mattering too.
ratpac_cache := $(RATROOT)/../build/CMakeCache.txt
ratpac_root  := $(shell sed -n 's|^ROOT_DIR:PATH=||p' $(ratpac_cache) 2>/dev/null)
root_directory ?= $(firstword $(wildcard $(ratpac_root) $(HOME)/root-install/cmake /usr/local/cmake))

host := $(shell hostname -s)
build_directory ?= build-$(host)
install_directory := $(PWD)/install-$(host)

all:
	ln -sf ../../cformat.sh ./.git/hooks/pre-commit
	cmake . -B$(build_directory) -DCMAKE_INSTALL_PREFIX=$(install_directory) \
	      -DCMAKE_CXX_COMPILER=$(cxx_compiler) -DCMAKE_C_COMPILER=$(cc_compiler) \
	      -DROOT_DIR=$(root_directory)
	cmake --build $(build_directory) -- $(MAKEFLAGS)
	cmake --install $(build_directory) &>/dev/null
	ln -sfn $(install_directory) install

clean:
	rm -rf $(build_directory) $(install_directory) apexpds.sh
