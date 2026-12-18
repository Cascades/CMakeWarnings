struct Incomplete;

void destroy(Incomplete *p)
{
    delete p;           // uw-warn: no destructor can be called
}
