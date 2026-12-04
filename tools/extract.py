# Strip raw 2352 MODE1 sectors to 2048-byte user data: extract.py in.bin out.iso
import sys
with open(sys.argv[1],'rb') as f, open(sys.argv[2],'wb') as o:
    while (s := f.read(2352)):
        o.write(s[16:2064])
