{
  description = "nai-kernel — optional host plugin for building and registering custom XNU kernels";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "aarch64-darwin" ];
      eachSystem = nixpkgs.lib.genAttrs systems;
      pkgsFor = system: import nixpkgs { inherit system; };

      mkPlugin = pkgs:
        let
          kclink = pkgs.fetchgit {
            url = "https://github.com/nai-virt/xnulinux.git";
            rev = "125a2b21e8f3be506c8d7d658b7dc20b07b9dbc4";
            sparseCheckout = [
              "scripts/kclink"
              "LICENSE"
              "LICENSES"
            ];
            hash = "sha256-PsyRmZKvGPdeyOWefgID4HQKS0mbf59P/SD7TxXdUXQ=";
          };
        in
        pkgs.runCommand "nai-kernel-0.1.0" {
          nativeBuildInputs = [ pkgs.makeWrapper ];
          meta = {
            description = "Optional host plugin for building and registering custom XNU kernels";
            license = pkgs.lib.licenses.gpl2Only;
            platforms = [ "aarch64-darwin" ];
          };
        } ''
          mkdir -p $out/bin $out/libexec/nai-kernel/scripts/kclink $out/share/doc/nai-kernel
          install -m 755 ${./nai-kernel} $out/libexec/nai-kernel/nai-kernel
          install -m 644 ${./scripts/wrap_im4p.py} $out/libexec/nai-kernel/scripts/wrap_im4p.py
          install -m 644 ${kclink}/scripts/kclink/*.py $out/libexec/nai-kernel/scripts/kclink/
          install -m 644 ${./README.md} $out/share/doc/nai-kernel/README.md
          install -m 644 ${./LICENSE} $out/share/doc/nai-kernel/LICENSE
          install -m 644 ${kclink}/LICENSE $out/share/doc/nai-kernel/LICENSE.xnulinux
          cp -R ${kclink}/LICENSES $out/share/doc/nai-kernel/xnulinux-LICENSES
          makeWrapper ${pkgs.python3}/bin/python3 $out/bin/nai-kernel \
            --add-flags $out/libexec/nai-kernel/nai-kernel
        '';
    in
    {
      packages = eachSystem (system: {
        default = mkPlugin (pkgsFor system);
        nai-kernel = mkPlugin (pkgsFor system);
      });

      apps = eachSystem (system: {
        default = {
          type = "app";
          program = "${self.packages.${system}.default}/bin/nai-kernel";
          meta = {
            description = "Build, import, and list custom XNU kernels for naiv";
          };
        };
      });

      checks = eachSystem (system:
        let
          pkgs = pkgsFor system;
          plugin = self.packages.${system}.default;
        in {
          default = pkgs.runCommand "nai-kernel-check" { } ''
            ${plugin}/bin/nai-kernel --help > $out
            NAI_KERNEL_SCRIPT=${plugin}/libexec/nai-kernel/nai-kernel \
              ${pkgs.python3}/bin/python3 ${./test_kernel.py}
            test -f ${plugin}/libexec/nai-kernel/scripts/kclink/kclink.py
            PYTHONPATH=${plugin}/libexec/nai-kernel/scripts/kclink \
              ${pkgs.python3}/bin/python3 -c 'import kclink, macho, kextld'
          '';
        });
    };
}
