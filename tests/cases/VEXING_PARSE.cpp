struct S { S(); };

void vexing()
{
    S s();              // uw-warn: declares a function, not an object
}
