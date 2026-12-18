[[deprecated]] int old_api();

int call()
{
    return old_api();   // uw-warn: deprecated
}
