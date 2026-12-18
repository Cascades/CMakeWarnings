void use(int *);

void vla(int n)
{
    int a[n];           // uw-warn: variable length array
    use(a);
}
