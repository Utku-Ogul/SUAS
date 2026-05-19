import math
from datetime import datetime

try:
    import piexif
    PIEXIF_AVAILABLE = True
except ImportError:
    PIEXIF_AVAILABLE = False


def _dms(deg_float):
    d = abs(deg_float)
    degrees = int(d)
    minutes_float = (d - degrees) * 60
    minutes = int(minutes_float)
    seconds = round((minutes_float - minutes) * 60 * 10000)
    return ((degrees, 1), (minutes, 1), (seconds, 10000))


def write_exif_gps(image_path, lat, lon, alt_m, heading_deg=None, timestamp=None):
    if not PIEXIF_AVAILABLE:
        return False
    if timestamp is None:
        timestamp = datetime.now()

    gps_ifd = {
        piexif.GPSIFD.GPSVersionID:    (2, 3, 0, 0),
        piexif.GPSIFD.GPSLatitudeRef:  'N' if lat >= 0 else 'S',
        piexif.GPSIFD.GPSLatitude:     _dms(lat),
        piexif.GPSIFD.GPSLongitudeRef: 'E' if lon >= 0 else 'W',
        piexif.GPSIFD.GPSLongitude:    _dms(lon),
        piexif.GPSIFD.GPSAltitudeRef:  0,
        piexif.GPSIFD.GPSAltitude:     (int(abs(alt_m) * 100), 100),
        piexif.GPSIFD.GPSMapDatum:     'WGS-84',
        piexif.GPSIFD.GPSDateStamp:    timestamp.strftime('%Y:%m:%d'),
        piexif.GPSIFD.GPSTimeStamp:    ((timestamp.hour, 1), (timestamp.minute, 1), (timestamp.second, 1)),
    }
    if heading_deg is not None:
        gps_ifd[piexif.GPSIFD.GPSImgDirectionRef] = 'T'
        gps_ifd[piexif.GPSIFD.GPSImgDirection]    = (int(heading_deg * 100), 100)

    exif_dict = {
        '0th':  {piexif.ImageIFD.Make: 'SUAS', piexif.ImageIFD.Model: 'MN505'},
        'Exif': {piexif.ExifIFD.DateTimeOriginal: timestamp.strftime('%Y:%m:%d %H:%M:%S')},
        'GPS':  gps_ifd,
    }
    try:
        piexif.insert(piexif.dump(exif_dict), image_path)
        return True
    except Exception as e:
        print(f"  [EXIF] Uyarı: {e}")
        return False
