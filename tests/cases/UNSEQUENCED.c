int unsequenced(int i)
{
    i = i++ + 1;        // uw-warn: i modified twice without a sequence point
    return i;
}
