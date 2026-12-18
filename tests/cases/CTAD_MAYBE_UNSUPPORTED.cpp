template <class T> struct Box { Box(T); };

Box b(1);               // uw-warn: deduction guides were not written for Box
