// MrMzMkr_StillLife_Pictures_Centered, The Sims 2 Legacy (Win32).
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>

// Zig/MinGW requires this symbol for a DLL linked without the C runtime.
DWORD _tls_index;
_Static_assert(sizeof(void *) == 4, "Legacy uses 32-bit window interfaces");

typedef struct { void **methods; } Window;
typedef struct { int left, top, right, bottom; } Rect;
typedef struct {
    uint8_t reserved[0xbc];
    Window *overlay;
} ScreenGrabber;

typedef unsigned char (__thiscall *Show)(ScreenGrabber *, unsigned, unsigned);
typedef Window *(__thiscall *Parent)(Window *);
typedef Window *(__thiscall *FindId)(Window *, unsigned);
typedef const Rect *(__thiscall *Bounds)(Window *);
typedef void (__thiscall *Offset)(Window *, int, int);
typedef unsigned char (__thiscall *Match)(void *, Window *);
typedef Window *(__thiscall *FindChild)(Window *, Match **);

#define METHOD(w, slot, type) ((type)(w)->methods[(slot) / 4])
static Show native_show;

static Rect screen_bounds(Window *w) {
    return *METHOD(w, 0xec, Bounds)(w);
}

// Native child search takes a one-method predicate. The reticle has no ID.
// The other bitmaps are the frame and hand, both much larger.
static unsigned char __thiscall is_reticle(void *unused, Window *child) {
    (void)unused;
    Rect r = screen_bounds(child);
    return r.right - r.left == 26 && r.bottom - r.top == 27;
}

static void center(Window *w, Rect part, Rect target) {
    int x = target.left + (target.right - target.left - (part.right - part.left)) / 2;
    int y = target.top + (target.bottom - target.top - (part.bottom - part.top)) / 2;
    if (x != part.left || y != part.top)
        METHOD(w, 0x10c, Offset)(w, x - part.left, y - part.top);
}

static void align_overlay(Window *overlay) {
    Window *parent = METHOD(overlay, 0x2c, Parent)(overlay);
    Window *frame = METHOD(overlay, 0x9c, FindId)(overlay, 0x6d3388d3);
    if (!parent || !frame) return;

    Rect viewport = screen_bounds(parent);
    Rect crop = screen_bounds(frame);
    int width = crop.right - crop.left, height = crop.bottom - crop.top;
    if (width <= 0 || height <= 0 || width > viewport.right - viewport.left ||
        height > viewport.bottom - viewport.top) return;

    Match test = is_reticle;
    Match *predicate = &test;
    Window *reticle = METHOD(overlay, 0xa0, FindChild)(overlay, &predicate);
    if (reticle) {
        Rect ink = screen_bounds(reticle);
        // AC990727 has one extra row below the green cross for its shadow.
        --ink.bottom;
        center(reticle, ink, crop);
    }

    // Move the draggable window by the frame's delta. Legacy reads this
    // same child's absolute bounds again when the player presses C.
    center(overlay, crop, viewport);
}

static unsigned char __thiscall show(ScreenGrabber *self, unsigned mode, unsigned flags) {
    unsigned char ok = native_show(self, mode, flags);
    if (ok && mode <= 2 && self->overlay) align_overlay(self->overlay);
    return ok;
}

static void install(uint8_t *base) {
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)base;
    IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + dos->e_lfanew);
    if (nt->FileHeader.TimeDateStamp != 0x679a72f7 ||
        nt->OptionalHeader.SizeOfImage != 0x13fd000) return;

    // Only the ScreenGrabber Show slot. Leave any existing override intact.
    void **slot = (void **)(base + 0xf7ad60);
    native_show = (Show)(base + 0x60ad21);
    if (*slot != (void *)native_show || slot[1] != base + 0x60923d ||
        slot[4] != base + 0x60a7d1) return;
    DWORD old, ignored;
    if (!VirtualProtect(slot, sizeof *slot, PAGE_READWRITE, &old)) return;
    InterlockedCompareExchangePointer(slot, (void *)show, (void *)native_show);
    VirtualProtect(slot, sizeof *slot, old, &ignored);
}

BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID reserved) {
    (void)module;
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) install((uint8_t *)GetModuleHandleW(NULL));
    return TRUE;
}
