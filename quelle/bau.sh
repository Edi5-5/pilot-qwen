#!/bin/sh
# Baut Pilot-Qwen.AppImage aus src/, Electron und dem AppImage-Starter
set -e; cd "$(dirname "$0")"; V=$(grep -o '"version":"[^"]*' src/fenster/package.json | cut -d'"' -f4); A=bau/AppDir; rm -rf bau/AppDir; mkdir -p $A
cp -r node_modules/electron/dist/. $A/; mv $A/electron $A/pilot-qwen; rm -f $A/chrome-sandbox $A/resources/default_app.asar; find $A/locales -name '*.pak' ! -name de.pak ! -name en-US.pak -delete
mkdir -p $A/resources/app; cp -r src/fenster/. $A/resources/app/; cp -r src/dienst $A/resources/app/dienst; rm -rf $A/resources/app/dienst/__pycache__
cp src/fenster/icon.png $A/pilot-qwen.png; cp src/fenster/icon.png $A/.DirIcon
printf '#!/bin/sh\nexec "$(dirname "$(readlink -f "$0")")/pilot-qwen" --ozone-platform=x11 "$@"\n' > $A/AppRun; chmod 755 $A/AppRun
printf '[Desktop Entry]\nType=Application\nName=Pilot Qwen\nExec=AppRun\nIcon=pilot-qwen\nCategories=Development;\n' > $A/pilot-qwen.desktop
[ -f bau/runtime ] || curl -sfL -o bau/runtime https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64
rm -f bau/x.sqfs; mksquashfs $A bau/x.sqfs -root-owned -noappend -comp zstd -Xcompression-level 19 -quiet -no-progress
cat bau/runtime bau/x.sqfs > "bau/Pilot-Qwen-$V.AppImage"; chmod 755 "bau/Pilot-Qwen-$V.AppImage"; rm bau/x.sqfs; ls -l bau/*.AppImage; sha256sum bau/*.AppImage
