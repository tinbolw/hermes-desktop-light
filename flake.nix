{
  description = "Unofficial remote-only Hermes Desktop Light for Linux x86_64";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      release = builtins.fromJSON (builtins.readFile ./release.json);
      pname = "hermes-light";
      version = pkgs.lib.removePrefix "v" release.tag;
      src = pkgs.fetchurl { inherit (release) url hash; };
      contents = pkgs.appimageTools.extract { inherit pname version src; };
      desktopItem = pkgs.makeDesktopItem {
        name = pname;
        desktopName = "Hermes Light";
        comment = "Remote-only desktop client for Hermes Agent";
        exec = pname;
        icon = pname;
        categories = [ "Development" ];
        terminal = false;
      };
      package = pkgs.appimageTools.wrapType2 {
        inherit pname version src;
        extraInstallCommands = ''
          install -Dm644 ${contents}/.DirIcon "$out/share/icons/hicolor/512x512/apps/${pname}.png"
          install -Dm644 ${desktopItem}/share/applications/${pname}.desktop "$out/share/applications/${pname}.desktop"
        '';
        meta = {
          description = "Remote-only Hermes Desktop Light client";
          homepage = "https://github.com/tinbolw/hermes-desktop-light";
          platforms = [ system ];
          mainProgram = pname;
        };
      };
    in {
      packages.${system} = { default = package; hermes-light = package; };
    };
}
