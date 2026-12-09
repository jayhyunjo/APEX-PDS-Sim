# Build and install directories are per-host.  /home is shared over NFS
# between aswork and wcgpu1, but a CMake cache bakes in absolute paths to
# ROOT, Geant4 and the system libraries, and those differ per machine --
# so a single `build/` gets silently corrupted by whichever host
# configured it last, and the resulting binary links that host's
# libraries.  `install` is symlinked to the current host's tree so
# `source install/bin/ptp.sh` keeps working unchanged.
# To reuse an existing tree instead:  make build_directory=build
host := $(shell hostname -s)
build_directory ?= build-$(host)
install_directory := $(PWD)/install-$(host)

all:
	ln -sf ../../cformat.sh ./.git/hooks/pre-commit
	cmake . -B$(build_directory) -DCMAKE_INSTALL_PREFIX=$(install_directory)
	cmake --build $(build_directory) -- $(MAKEFLAGS)
	cmake --install $(build_directory) &>/dev/null
	ln -sfn $(install_directory) install

clean:
	rm -rf $(build_directory) $(install_directory) theia.sh
