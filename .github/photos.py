"""Site photo helper for the "Site photos" workflow.
unpack <dir>  write every zip batch in <dir> into p/ (each zip has map.json: entry name -> site path)
sizes         write p/sizes.json: {path: short side in px} for every photo in p/
"""
import glob, json, os, re, struct, sys, zipfile

OK = re.compile(r'^p/[a-z0-9][a-z0-9/_.-]*\.(jpg|png|webp)$')


def unpack(d):
    n = 0
    for z in sorted(glob.glob(os.path.join(d, '*.zip'))):
        with zipfile.ZipFile(z) as f:
            m = json.loads(f.read('map.json'))
            for entry, path in m.items():
                if not OK.match(path) or '..' in path:
                    print('skipped bad path', path)
                    continue
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'wb') as out:
                    out.write(f.read(entry))
                n += 1
    print('photos written:', n)
    open('/tmp/msg', 'w').write(f'{n} from batch')


def px(b):
    """Short side in px from the file header (JPEG, PNG, WebP); 0 if unknown."""
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        w, h = struct.unpack('>II', b[16:24]); return min(w, h)
    if b[:2] == b'\xff\xd8':
        i = 2
        while i < len(b) - 9:
            if b[i] != 0xFF: i += 1; continue
            mk = b[i + 1]; ln = struct.unpack('>H', b[i + 2:i + 4])[0]
            if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack('>HH', b[i + 5:i + 9]); return min(w, h)
            i += 2 + ln
        return 0
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        t = b[12:16]
        if t == b'VP8X':
            return min(1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little'))
        if t == b'VP8 ':
            w, h = struct.unpack('<HH', b[26:30]); return min(w & 0x3fff, h & 0x3fff)
        if t == b'VP8L':
            v = int.from_bytes(b[21:25], 'little'); return min((v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1)
    return 0


def sizes():
    out = {}
    for path in glob.glob('p/**/*', recursive=True):
        if os.path.isfile(path) and OK.match(path):
            with open(path, 'rb') as f:
                out[path] = px(f.read(65536))
    with open('p/sizes.json', 'w') as f:
        json.dump(out, f, separators=(',', ':'), sort_keys=True)
    print('sizes:', len(out))


if __name__ == '__main__':
    unpack(sys.argv[2]) if sys.argv[1] == 'unpack' else sizes()
