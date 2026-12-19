"""Build standalone, resolution-specific viewfinder UI overrides. No game writes."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from src.dbpf import Key, package_bytes

# Painting, vertical photo, horizontal photo. Keep both UI size classes.
SIZES = {
    0xA99D8A11: {0x3C605F90: (340, 590), 0x3C605F97: (420, 560), 0x3C605F95: (560, 420)},
    0x08000600: {0x3C605F90: (245, 422), 0x3C605F97: (300, 400), 0x3C605F95: (400, 300)},
}
RESOLUTIONS = (
    (800, 600), (1024, 768), (1152, 864), (1280, 720), (1280, 800),
    (1280, 960), (1280, 1024), (1360, 768), (1366, 768), (1440, 900),
    (1536, 864), (1600, 900), (1600, 1200), (1680, 1050), (1920, 1080),
    (1920, 1200), (2048, 1152), (2560, 1080), (2560, 1440), (2560, 1600),
    (3440, 1440), (3840, 2160), (5120, 1440),
)
OUT = Path(__file__).resolve().parents[1] / "downloads/Ultimate"
NAME = "MrMzMkr_StillLife_Pictures_Centered"
ARCHIVE = OUT / f"{NAME}_UC.zip"


def window(kind, x, y, width, height, properties):
    """GZ areas store the two corners. Children use panel-local coordinates."""
    return (
        f'<LEGACY clsid=GZWin{kind} iid=IGZWin{kind} '
        f'area=({x},{y},{x+width},{y+height}) '
        'winflag_visible=yes winflag_enabled=yes winflag_moveable=yes '
        'winflag_sizeable=no winflag_sortable=no winflag_acceptfocus=yes '
        'winflag_pbufftrans=yes winflag_pbufferase=yes winflag_mousetrans=no '
        f'{properties} >'
    )


def bitmap(image, x, y, w, h, *, frame=False):
    # IDs refer to the player's graphics. Only the crop frame has a control ID.
    params = ('winflag_pbuff=yes winflag_alphablend=yes winflag_ignoremouse=no '
              'transparentbkg=yes notify=no wparam="0x0300d422,uint32,1" '
              f'image={{499db772,{image}}} ')
    params += 'id=0x6d3388d3 edgeimage=yes' if frame else 'edgeimage=no'
    return window("BMP", x, y, w, h, params)


def layout(width, height, w, h):
    if width < w or height < h:
        raise ValueError("Viewport smaller than viewfinder")
    # The panel fits the crop exactly so dragging never has to account for
    # invisible side margins. The cross has one extra row for its shadow.
    rows = [
        f"# {NAME}",
        window("Gen", (width-w)//2, (height-h)//2, w, h,
               'winflag_ignoremouse=yes winflag_alphablend=yes winflag_pbuff=no '
               'fill=no outline=no titlebar=no moveable=no sizeable=no paint=yes '
               'closevisible=no gobackvisible=no minmaxvisible=no defaultkeys=no'),
        '<CHILDREN>',
        bitmap("ac990726", 0, 0, w, h, frame=True),
        bitmap("ac990727", (w-26)//2, (h-26)//2, 26, 27),
        bitmap("ac990725", 10, 8, 51, 42),
    ]
    # Use the game's localized strings with short fallbacks.
    for label, resource, y, align in (("Esc - Cancel", "00a90024", 92, "lefttop"),
                                      ("C - Capture", "00a90023", 50, "leftbottom")):
        for d, color in ((1, "(5,6,113)"), (0, "(0,255,0)")):
            rows.append(window("Text", 9+d, y+d, w-19, 42,
                'winflag_pbuff=no winflag_alphablend=no winflag_ignoremouse=no '
                'font=DefaultFont15 wrapped=yes opaque=no notify=no gutters=(2,2) '
                f'align={align} forecolor={color} caption="{label}" '
                f'captionres={{7fa7dc7c,{resource}}}'))
    rows.append('</CHILDREN>')
    return ("\r\n".join(rows) + "\r\n").encode("ascii")


def build(width, height):
    return package_bytes({
        Key(0, group, instance): layout(width, height, w, h)
        for group, modes in SIZES.items()
        for instance, (w, h) in modes.items()
    })


def filename(w, h):
    return f"{NAME}_{w}x{h}.package"


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "build" / ARCHIVE.name
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for w, h in RESOLUTIONS:
            archive.writestr(filename(w, h), build(w, h))
