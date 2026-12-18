// GCC only treats the packed attribute as packing, not #pragma pack.
#ifdef _MSC_VER
#pragma pack(push, 1)
struct P { char c; int i; };
#pragma pack(pop)
#else
struct __attribute__((packed)) P { char c; int i; };
#endif

int *member(struct P *p)
{
    return &p->i;       // uw-warn: may be unaligned
}
