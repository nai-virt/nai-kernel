# nai-kernel

Build and register custom XNU kernel caches for [naiv](https://github.com/nai-virt/naiv) on Apple Silicon. The `naiv kernel` command runs `nai-kernel` from your `PATH`.

## Install

```sh
nix profile add 'git+https://github.com/nai-virt/nai-kernel.git'
naiv kernel ls
```

The Nix package includes [kclink](https://github.com/nai-virt/xnulinux/tree/125a2b21e8f3be506c8d7d658b7dc20b07b9dbc4/scripts/kclink) and [wrap_im4p.py](scripts/wrap_im4p.py). To run directly from a checkout, put this directory on `PATH` and set `NAI_KCLINK_DIR` to the directory containing `kclink.py` for builds.

## Import a kernel cache

```sh
naiv kernel import ./kernelcache.im4p --build 25F71 --name naios
naiv kernel ls --json
```

`--build` identifies the guest OS build. Both `25F71` and `26.5-25F71` register the kernel under `$NAI_DATA_DIR/kernels/25F71/naios/`. The default data directory is `~/.nai`. Importing a kernel leaves existing images unchanged.

## Build from source

The supported target is Darwin on VMAPPLE for macOS 26.5 (25F71). You need Xcode, the matching [Kernel Debug Kit](https://developer.apple.com/download/all/), a macOS SDK prepared for XNU, and an unpacked `kernelcache.release.vma2` from the matching IPSW. Supply these files locally.

Choose a workspace path without spaces. Follow the [XNU build prerequisites](https://github.com/nai-virt/xnu/blob/naios-26.5/README.md#prerequisites-for-external-developers) to prepare the SDK, including the XNU headers and libfirehose.

```sh
export NAI_XNU_DIR="$HOME/.nai/xnu"
git clone --branch naios-26.5 https://github.com/nai-virt/xnu.git \
  "$NAI_XNU_DIR/src/xnu-12377.121.6"

naiv kernel build 26.5-25F71 --from-source --branch naios-26.5 \
  --sdk /path/to/MacOSX.sdk \
  --base-kc /path/to/kernelcache.release.vma2.macho
```

`--from-source` runs `make` in the local XNU checkout for `RELEASE ARM64 VMAPPLE`, then links, packages and registers the kernel. `NAI_XNU_DIR` can also point directly to an existing XNU checkout. `--branch` checks the current branch without changing it.

The default paths are `$NAI_XNU_DIR/sdk/MacOSX.sdk` and `$NAI_XNU_DIR/work/25F71/kernelcache.release.vma2.macho`. If the workspace has no SDK, the plugin uses Xcode’s selected macOS SDK. To extract the base cache from an IPSW, pass `--ipsw /path/to/restore.ipsw` and install `pyimg4` or `img4tool`.

## Reuse local objects

After a source build, use `--prebuilt-objects` to skip compilation. Keep the local XNU build tree and its link inputs in place. Use `--obj-dir` to select a different `BUILD/obj/RELEASE_ARM64_VMAPPLE` directory. The plugin never downloads object archives. For objects without a Git checkout, `--branch` can only check the target’s default branch name.

The [builder image recipe](https://github.com/nai-virt/naiv/blob/main/images/macos/xnu-builder.Dockerfile) installs the KDK. Before running [kernel.Dockerfile](https://github.com/nai-virt/naiv/blob/main/images/macos/kernel.Dockerfile), supply `nai-kernel` on the builder’s `PATH` and make the SDK, base cache and XNU objects available in its workspace. With those files in the default locations, you can run the same command locally.

```sh
nai-kernel build 26.5-25F71 --prebuilt-objects --branch naios-26.5 \
  --out /tmp/nai-out/kernelcache.im4p
```

`--out` writes a standalone IM4P and leaves the local registry untouched. Omit it to register the kernel for a later image build.

## License

[GPL-2.0-only](LICENSE)
