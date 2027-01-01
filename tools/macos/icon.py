"""Encode the Studio bar mark as an app icon without a platform-specific icon tool."""
import struct
import zlib


def chunk(kind, raw):
    return struct.pack(">I",len(raw))+kind+raw+struct.pack(">I",zlib.crc32(kind+raw))


def png(size):
    raw=bytearray()
    for j in range(size):
        y=(j+.5)*100/size
        raw.append(0)
        for i in range(size):
            x=(i+.5)*100/size
            dx=max(0,abs(x-50)-24)
            dy=max(0,abs(y-50)-24)
            if dx*dx+dy*dy>19**2:
                raw.extend((0,0,0,0))
                continue
            t=(x+y)/200
            color=(int(36-25*t),int(54-35*t),int(77-44*t),255)
            for k in range(3):
                if 24+k*20<=x<36+k*20 and 46-k*11<y<=74:
                    color=(int(148-61*t),int(255-25*t),int(219-22*t),255)
            raw.extend(color)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">2I5B",size,size,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b"")


def icns():
    frames=bytearray()
    for kind,size in [(b"icp4",16),(b"icp5",32),(b"icp6",64),(b"ic07",128),(b"ic08",256),(b"ic09",512),(b"ic10",1024)]:
        image=png(size)
        frames.extend(kind+struct.pack(">I",8+len(image))+image)
    return b"icns"+struct.pack(">I",8+len(frames))+frames
