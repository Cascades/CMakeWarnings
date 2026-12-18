void never_throws() noexcept
{
    throw 1;            // uw-warn: will call std::terminate
}
