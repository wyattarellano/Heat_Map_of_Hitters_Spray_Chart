{
  description = "Dev environment for the hitter spray chart heat map";

  inputs.nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1"; # unstable Nixpkgs

  outputs =
    { self, ... }@inputs:

    let
      supportedSystems = [
        "x86_64-linux"
        "aarch64-linux"
        "aarch64-darwin"
      ];
      forEachSupportedSystem =
        f:
        inputs.nixpkgs.lib.genAttrs supportedSystems (
          system:
          f {
            inherit system;
            pkgs = import inputs.nixpkgs { inherit system; };
          }
        );

      /*
        Python version for the virtual environment.
        If you change it, delete `.venv` and re-enter
        the shell so it gets rebuilt for the new version.
      */
      version = "3.14";
    in
    {
      devShells = forEachSupportedSystem (
        { pkgs, system }:
        let
          concatMajorMinor =
            v:
            pkgs.lib.pipe v [
              pkgs.lib.versions.splitVersion
              (pkgs.lib.sublist 0 2)
              pkgs.lib.concatStrings
            ];

          python = pkgs."python${concatMajorMinor version}";
        in
        {
          default = pkgs.mkShellNoCC {
            venvDir = ".venv";

            # pip-installed packages (numpy, pandas, pyarrow, ...) need libstdc++,
            # which NixOS doesn't keep in the usual place.
            LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [ pkgs.stdenv.cc.cc.lib ];

            # Creates .venv the first time, then installs requirements.txt
            postVenvCreation = ''
              unset SOURCE_DATE_EPOCH
              pip install -r requirements.txt
            '';

            # Don't put a `shellHook` here: it would stop venvShellHook from running.
            postShellHook = ''
              unset SOURCE_DATE_EPOCH

              venvVersionWarn() {
                  local venvVersion
                  venvVersion="$("$venvDir/bin/python" -c 'import platform; print(platform.python_version())')"

                  [[ "$venvVersion" == "${python.version}" ]] && return

                  cat <<EOF
              Warning: Python version mismatch: [$venvVersion (venv)] != [${python.version}]
                       Delete '$venvDir' and reload to rebuild for version ${python.version}
              EOF
              }

              venvVersionWarn
            '';

            packages =
              (with python.pkgs; [
                venvShellHook
                pip
              ])
              ++ (with pkgs; [
                basedpyright # Python LSP for Neovim
                ruff # linter + formatter (also an LSP)
              ])
              ++ [ self.formatter.${system} ];
          };
        }
      );

      formatter = forEachSupportedSystem ({ pkgs, ... }: pkgs.nixfmt);
    };
}
