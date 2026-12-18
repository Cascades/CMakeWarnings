typedef int (*fn_t)(double);

int g(int, int);

fn_t cast()
{
    return (fn_t)g;     // uw-warn: incompatible function type
}
