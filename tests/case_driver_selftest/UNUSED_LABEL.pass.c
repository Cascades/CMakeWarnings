// selftest-expect: pass
void unused_label(void)
{
unused:             // uw-warn
    ;
}
