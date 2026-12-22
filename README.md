# nai-kernel

`nai-kernel` is the optional host-side plugin behind `nai kernel`. It imports, builds, and registers custom XNU kernel caches for nai.

It is a separate executable from the `nai` runtime. The runtime does not link against it, and it does not contain the XNU source or Apple's KDK, IPSW, or kernel caches.

## Requirements

- Apple Silicon macOS with Xcode's command-line tools (`xcrun`, `clang`, and `codesign`).
- The Apple Kernel Debug Kit for the target macOS build, normally installed under `/Library/Developer/KDKs`.
- A base `kernelcache.release.vma2` Mach-O, usually extracted from a local IPSW, or an explicit unpacked path.
- XNU build objects for the target build. Point `NAI_XNU_DIR` at the working tree or pass `--obj-dir`.

Apple components are obtained locally under Apple's terms. This repository does not redistribute them.

## Installation

With Nix, the flake provides the plugin together with the `kclink` and `wrap_im4p.py` it invokes:

```sh
nix run github:nai-vm/nai-kernel -- --help
nix profile install github:nai-vm/nai-kernel
```

Without Nix, clone this repository and provide `kclink` separately:

```sh
export NAI_KCLINK_DIR=/path/to/xnulinux/scripts/kclink
export NAI_XNU_DIR=$HOME/.nai/xnu
./nai-kernel --help
```

`kclink` is maintained in the [nai-vm/xnulinux fork](https://github.com/nai-vm/xnulinux) under `GPL-2.0-only`. `wrap_im4p.py` is part of this repository.

## Usage

The `nai` CLI dispatches `nai kernel ...` to `nai-kernel` on `PATH`:

```sh
nai kernel ls
nai kernel import ./kernelcache.custom.im4p --build 26.5-25F71 --name naios
nai kernel build 26.5-25F71 --name naios \
  --obj-dir /path/to/BUILD/obj/RELEASE_ARM64_VMAPPLE \
  --base-kc /path/to/kernelcache.release.vma2.macho
```

`build` also accepts `--kdk`, `--ipsw`, `--sdk`, and `--kclink-dir` for explicit paths. The current supported target is listed by `nai kernel ls`.

Registered kernels are written below `$NAI_DATA_DIR/kernels` (default `$HOME/.nai/kernels`). Importing or building a kernel does not modify an image until a later image build binds that kernel as its independent kernel layer.

## License

This plugin is licensed under `GPL-2.0-only`; see [LICENSE](LICENSE). `kclink` keeps its own `GPL-2.0-only` license and attribution in the nai-vm/xnulinux repository.
