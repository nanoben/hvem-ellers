#!/bin/zsh
cd "${0:A:h}/spil" || exit 1
if ! command -v python3 >/dev/null || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  echo "Spillet mangler Python 3. Hent det gratis paa https://www.python.org/downloads/ og proev igen."; read -k1 "?Tryk paa en tast for at lukke."; exit 1
fi
exec caffeinate -di python3 server.py --aabn
