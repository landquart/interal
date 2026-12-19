set -eu
mkdir -p fl
dpkg-deb --fsys-tarfile fl.deb |tar xf - -C fl ./usr/bin/analyzer ./usr/lib ./usr/share/freeling/config ./usr/share/freeling/es ./usr/share/freeling/common
