int no_default(int x)
{
    switch (x) {    // uw-warn
    case 1:
        return 1;
    }
    return 0;
}
