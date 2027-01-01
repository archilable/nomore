set -e; cd "$(dirname "$0")/.."; W=${PRETENDARD:-/home/user/pkg/package/dist/web/static/woff2}; J=${PRETENDARD_JP:-/home/user/pkg/jp/package/dist/public/static}
python3 - <<'P'
import re;h=''.join(open(f,encoding='utf8').read() for f in('preview/index.html','dist/404.html'));open('/tmp/all.txt','w').write(''.join(sorted(set(h)|set(map(chr,range(32,127)))))+'‘’“”…·—–㎡')
P
for p in 400:Regular 500:Medium 600:SemiBold;do pyftsubset $W/Pretendard-${p#*:}.woff2 --text-file=/tmp/all.txt --flavor=woff2 --layout-features='kern,liga,calt,tnum,ccmp' --output-file=src/fonts/pt-${p%:*}.woff2;done
for p in 400:Regular 500:Medium;do pyftsubset $J/PretendardJP-${p#*:}.otf --text-file=/tmp/all.txt --flavor=woff2 --layout-features='kern,liga,palt,ccmp,locl' --output-file=src/fonts/ptj-${p%:*}.woff2;done
:; ls -la src/fonts
