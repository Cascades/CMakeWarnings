int shadow_parameter(int p)
{
    {
        int p = 2;  // uw-warn: hides the parameter
        return p;
    }
}
