struct Base { virtual void f(); ~Base(); };     // uw-warn: virtual functions, non-virtual destructor
