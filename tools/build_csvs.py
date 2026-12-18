"""Build categorised CSVs from parsed.json + mapping.txt.

usage: python -I build_csvs.py <parsed.json> <mapping.txt> <out_dir>
"""
import sys, os, re, csv, json
from collections import defaultdict, Counter

PARSED, MAPPING, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
D = json.load(open(PARSED, encoding="utf-8"))

# ----------------------------------------------------------------------------- categories
CAT = {
    "CONV": "Conversions & Type Compatibility",
    "CMP": "Comparisons & Tautologies",
    "UNUSED": "Unused & Unreachable Code",
    "INIT": "Initialization & Uninitialized Use",
    "SHADOW": "Shadowing & Name Hiding",
    "FLOW": "Control Flow & Switch",
    "EXPR": "Suspicious Expressions & Precedence",
    "FMT": "Format Strings",
    "MEM": "Memory, Pointers & Bounds",
    "LIFE": "Lifetime & Dangling",
    "CLASS": "Classes, Inheritance & Special Members",
    "CAST": "Casts",
    "ARITH": "Arithmetic, Shifts & Overflow",
    "PP": "Preprocessor, Macros & Source Encoding",
    "DECL": "Declarations, Prototypes & Linkage",
    "DEPR": "Deprecated Features",
    "STD": "Standards Conformance & Extensions",
    "ATTR": "Attributes",
    "TMPL": "Templates & Concepts",
    "EXC": "Exceptions",
    "MOVE": "Move Semantics & Performance",
    "THREAD": "Concurrency & Thread Safety",
    "SEC": "Security & Hardening",
    "ANALYZER": "Static Analyzer (GCC -fanalyzer)",
    "DOC": "Documentation Comments",
    "BUILD": "Build, Modules, PCH & Command Line",
    "OBJC": "Objective-C",
    "GPU": "OpenMP, GPU & Offload",
    "ABI": "Platform, ABI & Layout",
    "OPT": "Optimization & Code Generation",
    "MANAGED": "C++/CLI, COM & WinRT",
    "GROUP": "Warning Groups & Diagnostic Control",
    "MISC": "Miscellaneous",
}

# Rules applied to a GCC/Clang flag name (without the leading -W), first match wins.
NAME_RULES = [
    ("GROUP", r"^(all|extra|everything|most|error(=.*)?|fatal-errors|system-headers|pedantic-errors|abi$|more|deprecated$|unused$|format=2$|conversion$|shadow-all$|implicit$|extra-warnings)$"),
    ("ANALYZER", r"^analyzer-"),
    ("DOC", r"^documentation"),
    ("THREAD", r"thread-safety|^atomic|^tsan|^lock|^consumed|^interference-size|^sync-|^invalid-memory-model|^function-effect|^perf-constraint"),
    ("GPU", r"openmp|openacc|cuda|^hip|hlsl|sycl|opencl|gpu|offload|nvcc|nvptx|amdgpu|spirv|^omp|^source-uses-openmp|^ptx|^vector-conversion"),
    ("OBJC", r"objc|^arc[-_]|^arc$|ivar|selector|protocol|property|^receiver|^super-class|^method-signatures|^implicit-retain-self|^incomplete-implementation|^nsobject|^object-literal|^deprecated-implementations|^dealloc|^explicit-ownership|^cstring-format-directive|^idiomatic-parentheses|^missing-method-return-type|^at-protocol|^class-varargs|^strict-selector|^cast-of-sel-type|^overriding-method-mismatch|^mismatched-(return|parameter)-types|^semicolon-before-method-body|^duplicate-method|^literal-range|^unknown-attributes-objc|^dictionary|^nonportable-cfstrings|^cfstring|^interface|^partial-availability|^objc|^setter|^getter|^nonnull-param|^direct-|^custom-atomic|^implicit-atomic|^readonly-iboutlet|^iboutlet|^gnu-folding-constant-objc|^undeclared-selector|^unused-property|^nsconsumed|^nsreturns|^weak-template-vtables-objc|^block-capture|^completion-handler|^called-once-parameter|^deprecated-objc|^ns-"),
    ("FMT", r"^format|printf|scanf|^nonliteral-format"),
    ("SHADOW", r"shadow|^overloaded-virtual|^hidden"),
    ("DEPR", r"deprecat|^register$|^volatile$|^comma-subscript|^c\+\+11-compat-deprecated|^ambiguous-ellipsis"),
    ("ANALYZER", r"^analyzer"),
    ("SEC", r"^stack-protector|^trampolines|^security|^spectre|^unsafe-buffer|^hardened|^stack-clash|^cet|^cfguard|^cfi|^stack-exhausted|^taint|^ptrauth"),
    ("UNUSED", r"^unused|unreachable|^used-but-marked-unused|unneeded|^unevaluated|^nodiscard|^discard|^unneeded"),
    ("INIT", r"uninitialized|^init-self|^reorder|missing-field-initializers|override-init|initializer-overrides|^missing-braces|^jump-misses-init|^designat|^c99-designator|^excess-initializers|^unterminated-string-init|^default-const-init|^static-self-init|^zero-init|^init-|^initializer|^braced-scalar-init|^missing-designated|^many-braces|^global-constructors|^exit-time-destructors|^static-in-inline|^jump-bypasses-init|^missing-field"),
    ("LIFE", r"dangling|return-local-addr|return-stack-address|lifetime|^use-after-free|^stack-address|^free-nonheap|^returning-stack|^address-of-temporary|^bind-to-temporary|^musttail-local-addr"),
    ("EXC", r"exception|noexcept|^terminate|^catch-value|^throw|^eh-|^unwind|^exceptions|^dynamic-exception|^cxx-?17-compat-mangling|^noexcept-type|^c\+\+17-compat-mangling"),
    ("MOVE", r"move|^range-loop|copy-elision|^performance|^inefficient|^return-std|^redundant-move|^pessimizing|^self-move|^large-by-value"),
    ("CAST", r"cast|reinterpret|^bad-function-cast|^useless-cast"),
    ("ARITH", r"^float-equal|^double-promotion|shift|div-by-zero|division-by-zero|^integer-overflow|^overflow$|^xor-used-as-pow|^absolute-value|^abs|^remainder|^arith|^unsigned-|^excess-precision|^constant-evaluated|^builtin-assume|^float-overflow|^float-zero|^literal-range|^implicitly-unsigned-literal|^constant-logical-operand|^nan-infinity|^floating-point|^int-to-void|^modulo"),
    ("CONV", r"conversion|narrowing|shorten|^float-conversion|^literal-conversion|truncat|^enum-int-mismatch|^incompatible-pointer|^int-conversion|^pointer-sign|^discarded-|^incompatible-function-pointer|^pointer-type-mismatch|^c\+\+11-narrowing|^bool-conversion|^null-conversion|^sign-conversion|^pmf-conversions|^class-conversion|^enum-conversion|^nonportable-vector|^incompatible-ms|^implicit-enum|^vector-conversion|^int-in-bool|^conversion"),
    ("CMP", r"sign-compare|compare|tautological|type-limits|^bool-operation|^logical-op$|^duplicated-cond|^nonnull-compare|^pointer-compare|^address$"),
    ("MEM", r"array-bounds|stringop|^alloc|^restrict|nonnull|^null|^mismatched-dealloc|^mismatched-new-delete|^memset|^sizeof|memaccess|memcall|buffer|^pointer-arith|^address-of-packed|^vla|^frame-address|^builtin-memcpy|^fortify|^array-parameter|^vla-parameter|^placement-new|^sized-deallocation|^delete-incomplete|^aligned-new|^strlcpy|^strncat|^suspicious-bzero|^dynamic-class-memaccess|^zero-length-bounds|^flex-array|^larger-than|^calloc|^array-|^malloc|^stack-usage|^frame-larger-than|^char-subscripts|^string-concatenation|^memsize|^user-defined-literals"),
    ("CLASS", r"virtual|override|dtor|destructor|^class|^non-template-friend|^ctor|^abstract|^base|^inaccessible|^effc|vtable|^final|^delete-non|^call-to-pure|^defaulted|^nontrivial|^non-pod|^subobject|^friend|^ctor-dtor-privacy|^mismatched-tags|^missing-override|^self-assign-overloaded|^conversion-null|^injected-class|^inconsistent-missing|^suggest-override|^suggest-final|^weak-vtables|^dynamic-class|^c\+\+-compat-class|^non-c-typedef-for-linkage|^anonymous-pack|^implicit-int-float"),
    ("TMPL", r"template|^ctad|^undefined-var-template|^undefined-func-template|^instantiation|^concept|^explicit-specialization|^dependent|^partial-spec|^unsupported-friend|^invalid-specialization|^missing-requires|^abbreviated-auto|^requires|^unsupported-target-opt"),
    ("PP", r"macro|^undef$|^undef-|pragma|^comment|^trigraph|include|^endif|^expansion-to-defined|^date-time|^cpp$|^extra-tokens|^header-guard|^invalid-pp|^embedded-directive|^variadic-macros|^disabled-macro|^unicode|^invalid-utf8|^normalized|^bidi|^ambiguous-macro|^backslash-newline|^line-directive|^nonportable-include|^#|^warnings$|^invalid-token-paste|^null-character|^invalid-source-encoding|^unknown-escape-sequence|^multichar|^four-char-constants|^char-subscripts|^trailing-whitespace|^leading-whitespace|^newline-eof|^missing-include|^poison|^unterminated|^c\+\+-keyword|^keyword-macro|^unicode-|^utf8|^source-mgr|^nonascii|^multi-line|^everything-macro|^builtin-macro|^reserved-macro|^embed|^dollar-in-identifier|^charsize|^character-conversion|^text-|^invalid-noreturn-x|^single-bit"),
    ("ATTR", r"attribute|^unknown-attributes|^noreturn|^missing-noreturn|^invalid-noreturn|^suggest-attribute|^gcc-compat|^declspec|^nullability|^availability|^unguarded-availability|^unknown-sanitizers|^missing-attributes|^ignored-attributes|^unsupported-availability|^cxx-attribute|^c\+\+.*-attribute|^aligned|^alias|^ignored-availability|^unknown-attribute|^strict-flex-arrays|^no-?inline|^cold|^pure|^const$|^malloc"),
    ("STD", r"pedantic|^c\+\+\d|^c\d\d|^cxx|^gnu|extension|^microsoft|compat|^long-long|^language-extension|^traditional|^declaration-after-statement|^ms-|^zero-length-array|^flexible-array|^nested-anon|^anonymous|^empty-translation-unit|^ansi|^iso|^future|^pre-c|^variadic|^binary-literal|^dollar|^keyword|^reserved|^non-gcc|^invalid-offsetof|^extra-semi|^empty-init-stmt|^main|^conditionally-supported|^return-type-c-linkage|^elaborated-enum-base|^c11|^c23|^c2x|^c2y|^c99|^c89|^c90|^empty-body-c|^long-double|^fixed-enum|^vla-extension|^zero-as-null|^cast-qual-unrelated|^complain-wrong-lang|^changes-meaning|^old-style-declaration|^inline-namespace|^for-loop-analysis|^bit-int|^complex-component|^c\+\+-compat|^comma$|^empty-decomposition|^excessive-|^builtin-declaration-mismatch|^math-errno|^pointer-integer-compare|^struct-tag|^tag|^implicit-void-ptr-cast|^jump-misses|^ms-bitfield|^nonstandard|^vexing-parse"),
    ("DECL", r"prototype|declaration|^implicit-int|^implicit-function|^old-style|^redundant-decls|^missing-variable|^missing-parameter|^nested-externs|^strict-prototypes|^duplicate-decl|^ignored-qualifiers|^vexing-parse|^empty-decl|^extern|^static|^linkage|^undefined-internal|^undefined-inline|^visibility|^weak|^odr|^global-module|^external-tu-local|^expose-global|^unused-member|^qualifier|^redeclared|^typedef|^duplicate-|^inline$|^missing-declarations|^implicit-decl|^return-mismatch|^dllimport|^dllexport|^multiple-parameter-fwd|^missing-prototypes|^header-hygiene|^decl|^subobject-linkage|^template-id-cdtor|^non-c-typedef|^builtin-requires-header|^incomplete|^requires-|^export|^module"),
    ("FLOW", r"switch|fallthrough|fall-through|return-type|^empty-body|misleading-indentation|dangling-else|infinite-recursion|goto|^loop|^for-loop|^duplicated-branches|^multistatement|^conditional-type-mismatch|^jump|^return-|^unreachable|^indirect-goto|^label|^missing-noreturn|^noreturn|^clobbered|^setjmp|^infinite-loop|^empty-for|^while-|^if-not-aligned"),
    ("EXPR", r"parentheses|^sequence-point|^unsequenced|^self-assign|^comma|^bool-operation|^logical|^misplaced|^suspicious|^string-plus|^char-subscripts|^bitwise|^int-in-bool|^assign|^xor|^sizeof-|^memset-transposed|^string-compare|^precedence|^dangling-field|^unused-comparison|^empty-condition|^conditional|^bitfield|^array-compare|^ternary|^address|^shift-op|^parenthes|^overlength|^redundant-parens|^extra-qualification|^missing-template-keyword"),
    ("BUILD", r"^module|^modules|^pch|precompiled|^invalid-pch|^driver|^unused-command-line|^unknown-argument|^option|^unknown-warning|^unused-command|^missing-include-dirs|^poison-system|^profile|^linker|^debug|^dwarf|^ignored-optimization|^invalid-command-line|^unsupported|^serialized|^atimport|^fuse-ld|^msvc-not-found|^clang-cl|^coverage|^lto|^missing-profile|^backend|^override-module|^experimental|^invalid-or-nonexistent|^stdlibcxx|^darwin|^ignored-pragma-optimize|^increment-bool|^gcc-install|^unused-but-set-glob|^unknown-pragma|^ignored-gch|^system-headers|^target|^missing-multilib|^arc-|^frame-pointer|^nonportable-private|^ms-|^private-|^incompatible-sysroot|^stdlib|^slh|^sanitize|^unknown-|^return-local|^unused-result-?$|^multi-gpu|^invalid-ios|^mismatched-|^hip-|^unsupported-"),
    ("ABI", r"^abi|^psabi|^padded|^packed|^align|^ms-bitfield|^bitfield-width|^struct-layout|^interrupt|^calling|^dll|^uuid|^arm|^x86|^mips|^power|^aarch64|^riscv|^sse|^avx|^excess-|^pointer-to-int|^scalar-storage-order|^if-not-aligned|^aix|^builtin|^asm|^inline-asm|^availability|^calling-convention|^gnu-alignof|^stack-|^unaligned|^large|^padded"),
    ("OPT", r"^inline|^unsafe-loop|^vectoriz|^aggressive-loop|^strict-aliasing|^strict-overflow|^disabled-optimization|^pass|^frame-larger-than|^stack-usage|^larger-than|^tls|^optimization|^missed|^openmp-simd|^hsa|^vector-operation-performance|^ignored-optimization|^unsafe-math|^fast-math|^nan-infinity-disabled|^cmse|^coro|^musttail|^no-sanitize"),
]

# Rules applied to free text (MSVC messages; fallback for GCC/Clang descriptions). First match wins.
TEXT_RULES = [
    ("SEC", r"spectre|/qspectre|security|/sdl|/guard|stack cookie|buffer security|/gs\b|xfg|control flow guard|warbird|\basan\b|address sanitizer|/fsanitize|run-time checking"),
    ("GPU", r"openmp|#pragma omp|\bomp\b|/qpar|auto-parallel|parallel_for|vectoriz|\bamp\b|tile_static|concurrency::"),
    ("BUILD", r"precompiled header|\bpch\b|command[- ]line|compiler option|header unit|module interface|global module fragment|private module fragment|module declaration|importing module|export module|purview of module|/analyze|/yc|/yu|/z7|\bifc\b|named reference|injected text file|invalid value '[^']*' for '/|full path|search path|json|file system error|/experimental|/exportheader|/headername|/constexpr|/d1initall|/presetpadding|allowed for option"),
    ("DEPR", r"deprecat|no longer (a )?supported|obsolete|anachronism"),
    ("MANAGED", r"/clr|\bclr\b|managed|__gc|\bwinrt\b|/zw|\bref class\b|value class|pin_ptr|gcroot|\bassembly\b(?! code)|meta-?data|\bmidl\b|\bidl\b|emitidl|dispinterface|dispid|type ?library|#import|typelib|\bguid\b|\buuid\b|\biid\b|clsid|__event|__hook|event source|\bevent\b|delegate|unbox|\bhandle\b|\binterface\b|attribute provider|\bcom\b|coclass|verifiable|unverifiable|\bmsil\b|\bil\b|webhosthidden|finalizer|initonly|sealed|explicit override|tostring|static constructor|raise method|generic parameter|imported item|could not import|cannot import|\bimport\b|common language runtime|compiled as native|modopt|accessor|setter|__clrcall|param ?array|loader lock|native type|native enum|assembly private"),
    ("STD", r"nonstandard extension|non-standard|vendor extension|/permissive|requires at least '?/std|requires at least 'language version'"),
    ("FMT", r"format string|format specifier|printf|scanf|variadic argument number|placeholders"),
    ("SHADOW", r"\bhides\b|\bhidden\b|shadow"),
    ("EXC", r"exception|noexcept|\bthrow|\bcatch|caught|/eh|unwind|__finally|__except|__try|\bseh\b"),
    ("INIT", r"uninitialized|not initialized|should be initialized|initialized after|initialization of a subobject|wrapped in braces|zero initialized|dynamically initialized|initialization area|initializer for|data initialized with compiler generated"),
    ("UNUSED", r"unreferenced|not referenced|has no effect|no effect|unreachable|discarding return value|is not used|not used|not required for this use|has been removed|no side effects, deleting"),
    ("MOVE", r"std::move|copy elision"),
    ("LIFE", r"address of local|temporary|dangling|lifetime|returning address"),
    ("ATTR", r"attribute|__declspec|declspec|\[\[|annotation|nodiscard"),
    ("ABI", r"alignment|aligned|padding|packing|layout|__unaligned|dll-interface|calling convention|inline assembl|in-line assembler|ptr operator|instruction|illegal size for operand|architecture|\barch\b|pentium|\barm\b|_m64|emms|code_seg|segment|long double|\bbased\b|__ptr64|__ptr32|__stdcall|__cdecl|__fastcall|__vectorcall|\babi\b|64 bits|64-bit|32-bit|frame pointer|/vd2|intrinsic|guest code"),
    ("CONV", r"conversion|convert|truncation|truncated|loss of data|narrowing|sign-extended|zero extending|indirection|incompatible types|different 'modifier' qualifiers|promoted|cannot be represented"),
    ("CMP", r"signed/unsigned|comparison|always (true|false)|always evaluates|boolean_value|can equal the given constant|is always"),
    ("CAST", r"\bcast\b|reinterpret_cast|static_cast|dynamic_cast|const_cast|casting"),
    ("ARITH", r"overflow|\bshift|divide by|mod by|division by zero|unary minus|integral constant|constant value|arithmetic|floating-point|\bfloat\b|double constant|out of range|negative"),
    ("PP", r"macro|#pragma|\bpragma\b|preprocessor|#include|include file|include path|#if|#endif|#define|#undef|\bdirective\b|trigraph|digraph|comment|code page|codepage|character set|escape sequence|universal[- ]character|unicode|utf-8|bidirectional|#warning|header-name|terminating|token|character constant|character in source|'#' operator|__va_args__|__va_opt__|__has_"),
    ("FLOW", r"switch|case label|fall-through|fallthrough|control paths|return a value|no return value|'void' function returning|empty controlled statement|recursive|\bgoto\b|\blabel\b|\bloop\b|noreturn|__assume|\bjump|never returns|flow in or out"),
    ("EXPR", r"precedence|parentheses|assignment used as a condition|assignment within|logical operation|bitwise|conditional expression is constant|comma operator|before comma|evaluation order|'\?:'|missing (an )?argument list|unsafe (use|mix) of|va_start|operand"),
    ("TMPL", r"template|specialization|instantiation|concept|requires|requirement|deduction guide|dependent name|dependent base|typename"),
    ("CLASS", r"virtual|override|destructor|constructor|base class|base-class|derived|copy constructor|assignment operator|member function|abstract class|vtable|vbtable|vtordisp|\bfriend\b|\bclass\b|\bstruct\b|\bunion\b|implicitly defined as deleted|'this'|\bmember\b|operator ->|operator \+\+|operator --|polymorphic|pure specifier|operator new|lambda"),
    ("STD", r"microsoft extension|/za\b|/ze\b|iso c\+\+|c\+\+ standard|requires at least|requires compiler flag|conformance|nonportable|non-portable|conditionally supported|requires use of the|c\+\+\d\d|c\+\+ does not support|keyword|empty statement|behavior change|undefined behavior"),
    ("MEM", r"pointer|buffer|array|bounds|\bnull\b|\bdelete\b|\bnew\b|alloc|memory|sizeof|address|offset|memset|storage space"),
    ("DECL", r"declar|prototype|definition|linkage|\bextern\b|\bstatic\b|storage class|storage-class|undefined; assuming|type specifier|qualifier|redefinition|\binline\b|decorated name|identifier|type name|enumeration|enumerator|enum\b|typedef|\bauto\b|actual parameter|formal parameter|parameter list|return type|modifier|namespace|in 'file1' and 'file2'|one definition rule|variable"),
    ("OPT", r"optimi[sz]|inlined|inline expansion|code generation|ltcg|/gl\b|\bpgo\b|profile|performance|/arch|asm|hybrid|elision|flow graph|constexpr"),
    ("BUILD", r"module|\boption\b|compiler flag|linker|object file|cannot open|section|version"),
    ("THREAD", r"thread|atomic|\block\b|mutex|volatile"),
]
TEXT_RX = [(k, re.compile(r, re.I)) for k, r in TEXT_RULES]

# Specific flag names (lower-case, without -W) whose primary category the generic rules get wrong.
NAME_OVERRIDES = {
    "": "GROUP", "cl4": "GROUP", "varargs": "EXPR", "aggregate-return": "ABI", "namespaces": "DECL",
    "nrvo": "MOVE", "prio-ctor-dtor": "ATTR", "strict-null-sentinel": "MEM", "subobject-linkage": "DECL",
    "non-c-typedef-for-linkage": "DECL", "template-id-cdtor": "TMPL", "volatile-register-var": "DECL",
    "write-strings": "CONV", "writable-strings": "CONV", "dangling-else": "FLOW", "free-nonheap-object": "MEM",
    "char-subscripts": "EXPR", "inline": "OPT", "auto-profile": "BUILD", "cannot-profile": "BUILD",
    "return-mismatch": "FLOW", "int-in-bool-context": "EXPR", "trivial-auto-var-init": "INIT",
    "if-not-aligned": "ABI", "invalid-constexpr": "STD", "overlength-strings": "STD",
    "builtin-declaration-mismatch": "DECL", "vexing-parse": "DECL", "constant-logical-operand": "EXPR",
    "unsafe-loop-optimizations": "OPT", "char-align": "ABI", "vec-elem-size": "ABI",
    "preferred-type-bitfield-width": "ATTR", "android-unversioned-fallback": "BUILD", "missing-sysroot": "BUILD",
    "multilib-not-found": "BUILD", "overriding-deployment-version": "BUILD", "liblto": "BUILD",
    "pgo-coverage": "BUILD", "unable-to-open-stats-file": "BUILD", "sarif-format-unstable": "BUILD",
    "clangir": "BUILD", "ctu": "BUILD", "extractapi-misuse": "BUILD", "apinotes": "BUILD", "auto-import": "BUILD",
    "invalid-feature-combination": "BUILD", "auto-disable-vptr-sanitizer": "BUILD",
    "invalid-no-builtin-names": "BUILD", "argument-outside-range": "EXPR", "argument-undefined-behaviour": "EXPR",
    "assume": "ATTR", "compound-token-split": "PP", "distributed-object-modifiers": "OBJC", "encode-type": "OBJC",
    "explicit-initialize-call": "OBJC", "dxil-validation": "GPU", "groupshared-initializer": "GPU",
    "higher-precision-for-complex-division": "ARITH", "overriding-complex-range": "ARITH", "import": "PP",
    "potentially-evaluated-expression": "EXPR", "redundant-defer": "FLOW", "sign-promo": "CONV",
    "signed-unsigned-wchar": "CONV", "tcb-enforcement": "SEC", "tu-local-entity-exposure": "DECL",
    "user-defined-warnings": "ATTR", "address-of-packed-member": "MEM", "stringop-truncation": "MEM",
    "init-list-lifetime": "LIFE", "maybe-musttail-local-addr": "LIFE", "musttail-local-addr": "LIFE",
    "unreachable-code": "UNUSED", "switch-unreachable": "FLOW", "deprecated-copy": "CLASS",
    "deprecated-copy-dtor": "CLASS", "deprecated-copy-with-dtor": "CLASS",
    "deprecated-copy-with-user-provided-dtor": "CLASS", "deprecated-copy-with-user-provided-copy": "CLASS",
    "conditionally-supported": "CLASS", "non-pod-varargs": "CLASS",
    # Clang review fixes
    "abstract-final-class": "CLASS", "abstract-vbase-init": "CLASS", "flag-enum": "ATTR",
    "overloaded-shift-op-parentheses": "EXPR", "shift-op-parentheses": "EXPR", "builtin-assume-aligned-alignment": "ATTR",
    "compound-token-split-by-space": "PP", "expansion-stmt-missing-braces": "STD", "misexpect": "OPT", "noderef": "MEM",
    "section": "ABI", "increment-bool": "DEPR", "target-clones-mixed-specifiers": "ATTR", "unknown-directives": "PP",
    "unknown-assumption": "ATTR", "hexagon-reserved-caller-saved": "ABI", "unique-object-duplication": "DECL",
    "rtti": "CLASS", "bridge-cast": "OBJC", "type-safety": "ATTR", "anonymous-pack-parens": "TMPL",
    "auto-storage-class": "STD", "bounds-safety-counted-by-elt-type-unknown-size": "MEM", "c++-hidden-decl": "STD",
    "constexpr-not-const": "STD", "elaborated-enum-class": "STD", "final-macro": "PP", "friend-enum": "STD",
    "invalid-initializer-from-system-header": "INIT", "override-module": "BUILD", "reduced-bmi-output-overrided": "BUILD",
    "retained-language-linkage": "DECL", "microsoft-void-pseudo-dtor": "STD", "qualified-void-return-type": "DECL",
    "slh-asm-goto": "SEC", "void-ptr-dereference": "MEM", "relaxed-constant-fold": "ARITH",
    "incompatible-ms-pragma-section": "PP", "incompatible-ms-struct": "ABI", "knr-promoted-parameter": "DECL",
    "auto-var-id": "OBJC", "sentinel": "ATTR", "static-float-init": "STD", "call-graph-section-no-prototype": "BUILD",
    "eager-load-cxx-named-modules": "BUILD", "legacy-constant-register-binding": "GPU", "ambiguous-delete": "MEM",
    "new-returns-null": "MEM", "avr-rtlib-linking-quirks": "BUILD", "ext-cxx-type-aware-allocators": "STD",
    "mix-packoffset": "GPU", "null-character": "PP", "restrict-expansion": "PP", "string-concatenation": "EXPR",
    "tentative-definition-array": "DECL", "tentative-definition-incomplete-type": "DECL", "user-defined-literals": "STD",
    "global-isel": "BUILD", "installapi-violation": "BUILD", "shadow-header": "PP", "comma": "EXPR",
    "for-loop-analysis": "FLOW", "return-type-c-linkage": "CLASS", "ms-bitfield-padding": "ABI",
    "math-errno-enabled-with-veclib": "BUILD", "excessive-regsave": "ABI", "main-attached-to-named-module": "BUILD",
    "bitfield-width": "ABI", "extra-qualification": "STD", "invalid-static-assert-message": "STD",
    "dynamic-debugging": "BUILD", "reference-tu-local-entity-in-other-tu": "DECL", "unsupported-target-opt": "BUILD",
    "discard-qual": "CONV", "function-multiversion": "ATTR", "ignored-base-class-qualifiers": "DECL",
    "ignored-reference-qualifiers": "DECL", "invalid-unevaluated-string": "STD", "simdlen": "GPU",
    "unused-command-line-argument": "BUILD", "unused-argument": "BUILD", "analyzer-incompatible-plugin": "BUILD",
    "synth": "OBJC",
}

# MSVC codes whose message keywords mislead the text rules.
MSVC_OVERRIDES = {
    "C4150": "MEM", "C4183": "DECL", "C4042": "DECL", "C4518": "DECL", "C4630": "DECL", "C4988": "DECL",
    "C4920": "DECL", "C4640": "THREAD", "C4711": "OPT", "C4733": "SEC", "C4091": "DECL", "C4430": "DECL",
    "C4854": "MEM", "C4119": "ABI", "C4123": "ABI", "C4220": "DECL", "C4412": "MANAGED", "C5247": "BUILD",
    "C5248": "BUILD", "C4401": "ABI", "C4446": "MANAGED", "C4564": "MANAGED", "C4487": "MANAGED",
}

NAME_RX = [(k, re.compile(r)) for k, r in NAME_RULES]


def cat_by_name(name):
    n = name.lower()
    if n in NAME_OVERRIDES:
        return NAME_OVERRIDES[n]
    for k, rx in NAME_RX:
        if rx.search(n):
            return k
    return None


def cat_by_text(text, exclude=()):
    for k, rx in TEXT_RX:
        if k not in exclude and rx.search(text or ""):
            return k
    return None


def flag_category(flag, text, lang_note=""):
    name = re.sub(r"^-W(no-)?", "", flag)
    if lang_note.lower().startswith("objective-c"):
        return CAT["OBJC"]
    k = cat_by_name(name) or cat_by_text(text, exclude=("MANAGED",)) or "MISC"
    return CAT[k]


# ----------------------------------------------------------------------------- GCC
G = D["gcc"]


def base_of(flag):
    return flag.split("=", 1)[0]


def gcc_positive(listed):
    return "-W" + listed[5:] if listed.startswith("-Wno-") else listed


def fix_typos(fl):
    return [re.sub(r"^-Wc\+\+(\d\d)compat$", r"-Wc++\1-compat", f) for f in fl]


WALL = set(base_of(f) for f in fix_typos(D["gcc_wall"]))
WEXTRA = set(base_of(f) for f in fix_typos(D["gcc_wextra"]))


def gcc_desc(v):
    paras = v.get("paras") or [v["description"]]
    out = ""
    for p in paras:
        p = re.sub(r"\s*(For example|For instance|Example)[^.]*:$", "", p).strip()
        p = re.sub(r"\s+:$", ".", p)
        if not p:
            continue
        out = (out + " " + p).strip()
        if len(out) > 260:
            break
    if len(out) > 600:
        cut = out[:600].rfind(". ")
        out = out[: cut + 1] if cut > 200 else out[:600] + "…"
    return out


def gcc_enabled_by(v, pos, base):
    by = []
    full = " ".join(v.get("paras") or []) + " " + v.get("full", "")
    if pos.startswith("-Wanalyzer"):
        by.append("-fanalyzer")
    elif v["listed_as"].startswith("-Wno-"):
        by.append("default")
    for sent in re.split(r"(?<=[.;])\s+", full):
        s = sent.lower()
        if "by default" in s and not re.search(r"\b(not|disabled|off)\b", s) and "default" not in by:
            if re.search(r"(enabled|on|issued|given|emitted|active|warns?)\b[^.]*by default", s) or "this is the default" in s:
                by.append("default")
        if re.search(r"(enabled|included|turned on|implied) (also )?(by|in|with)", s) or "is also enabled by" in s:
            for f in re.findall(r"(-W[\w+=#-]+|-pedantic\b|-fanalyzer)", sent):
                f = f.rstrip(".,;")
                if f in (pos, base) or f.startswith("-Wno-"):
                    continue
                if f not in by:
                    by.append(f)
    if base in WALL and "-Wall" not in by:
        by.append("-Wall")
    if base in WEXTRA and "-Wextra" not in by:
        by.append("-Wextra")
    # keep it short & ordered
    order = {"default": 0, "-Wall": 1, "-Wextra": 2, "-Wpedantic": 3}
    by = sorted(set(by), key=lambda x: (order.get(x, 9), x))
    return "; ".join(by[:6]) if by else "explicit only"


def gcc_lang(v):
    if v["lang_note"]:
        return v["lang_note"]
    if v["page"].startswith("C++"):
        return "C++"
    if v["page"].startswith("Static"):
        return "C/C++ (with -fanalyzer)"
    return "all"


gcc_rows = []
gcc_by_pos = {}
for listed, v in G.items():
    pos = gcc_positive(listed)
    if pos in {r["flag"] for r in gcc_rows}:
        continue  # the manual documents a few options twice (e.g. -Winterference-size)
    base = base_of(pos)
    desc = gcc_desc(v)
    if pos in ("-Werror=", "-Werror"):
        cat = CAT["GROUP"]
    else:
        cat = flag_category(pos, desc, v["lang_note"])
        if v["page"].startswith("Static"):
            cat = CAT["ANALYZER"]
    row = dict(flag=pos, listed_in_manual_as=listed, base_flag=base, category=cat, language=gcc_lang(v),
               enabled_by=gcc_enabled_by(v, pos, base), description=desc, manual_section=v["page"], doc_url=v["url"])
    gcc_rows.append(row)
    gcc_by_pos.setdefault(pos, row)
    gcc_by_pos.setdefault(base, row)

# ----------------------------------------------------------------------------- Clang
C = {k: v for k, v in D["clang"].items() if k.startswith("-W")}
children = {k: list(dict.fromkeys(v["controls"] + v["also_controls"] + ([v["synonym"]] if v["synonym"] else []))) for k, v in C.items()}
parents = defaultdict(list)
for p, ch in children.items():
    for c in ch:
        parents[c].append(p)


def closure(root):
    seen, stack = set(), [root]
    while stack:
        n = stack.pop()
        for c in children.get(n, []):
            if c not in seen:
                seen.add(c)
                stack.append(c)
    return seen


IN = {g: closure(g) for g in ("-Wall", "-Wextra", "-Wpedantic", "-Wmost", "-Wconversion", "-Wformat=2")}


def clang_kind(v):
    if v["noop"]:
        return "no-op (accepted for GCC compatibility)"
    if v["synonym"] and not v["diagnostics"]:
        return "alias of " + v["synonym"]
    if v["diagnostics"] and (v["controls"] or v["also_controls"]):
        return "diagnostics + subgroups"
    if v["diagnostics"]:
        return "diagnostics"
    if v["controls"] or v["also_controls"]:
        return "group only"
    return "no documented diagnostics"


def clang_enabled_by(flag, v, depth=0):
    if v["noop"]:
        return "n/a (no-op)"
    if v["synonym"] and not v["diagnostics"] and v["synonym"] in C and depth < 5:
        return clang_enabled_by(v["synonym"], C[v["synonym"]], depth + 1)  # an alias behaves like its target
    by = []
    if v["default"] == "yes":
        by.append("default")
    elif v["default"] == "some":
        by.append("default (some diagnostics)")
    for g in ("-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-Wformat=2"):
        if flag in IN[g]:
            by.append(g)
    return "; ".join(by) if by else "explicit only (or -Weverything)"


def clang_text(v):
    return " ".join(v["diagnostics"][:6])


GCC_NAMES = set(gcc_by_pos)

clang_rows = []
for flag, v in sorted(C.items(), key=lambda kv: kv[0].lower()):
    diags = v["diagnostics"]
    ex = " || ".join(d[:220] for d in diags[:3])
    if len(diags) > 3:
        ex += f" || … (+{len(diags) - 3} more)"
    sev = Counter(s for s in v["severities"] if s)
    cat = flag_category(flag, clang_text(v))
    if flag in ("-Wall", "-Wextra", "-Weverything", "-Wmost", "-Wpedantic", "-Wconversion", "-Wformat=2",
                "-Wunused", "-Wdeprecated", "-Wshadow-all", "-Wmore", "-Wextra-tokens") and flag != "-Wextra-tokens":
        cat = CAT["GROUP"]
    clang_rows.append(dict(
        flag=flag, category=cat, kind=clang_kind(v), enabled_by=clang_enabled_by(flag, v),
        controls=" ".join(children.get(flag, [])), controlled_by=" ".join(sorted(set(parents.get(flag, [])))),
        diagnostic_count=len(diags), severities=", ".join(f"{k}:{n}" for k, n in sev.most_common()),
        example_diagnostics=ex, same_name_in_gcc="yes" if flag in GCC_NAMES else "no",
        doc_url="https://clang.llvm.org/docs/DiagnosticsReference.html#" + v["anchor"]))
clang_by = {r["flag"]: r for r in clang_rows}

# ----------------------------------------------------------------------------- MSVC
M = D["msvc"]


PL_PATH = os.path.join(os.path.dirname(PARSED), "msvc_page_levels.json")
PAGE_LEVELS = json.load(open(PL_PATH)) if os.path.exists(PL_PATH) else {}


def msvc_enabled_at(v, levels):
    if v["off_by_default"]:
        return "off by default (/Wall, /wN#### or #pragma warning(default))"
    if levels:
        return "/W" + min(levels)
    return ""


def msvc_status(v):
    st = []
    for s in v["status"]:
        s2 = s.strip().lower()
        if s2 == "off":
            continue
        if s2 == "error":
            st.append("error by default")
        elif s2:
            st.append(s.strip())
    return "; ".join(dict.fromkeys(st))


msvc_rows = []
for code, v in sorted(M.items()):
    cat = CAT[MSVC_OVERRIDES.get(code) or cat_by_text(v["message"]) or "MISC"]
    levels, note, status = v["levels"], "", msvc_status(v)
    pl = PAGE_LEVELS.get(code, {})
    if pl.get("levels") and pl["levels"] != levels:
        note = (f"The overview table lists level {'/'.join(levels) or '(none)'}; the warning's own page "
                f"('{pl['title']}') says level {'/'.join(pl['levels'])}, which is used here.")
        levels = pl["levels"]
    if "error" in pl.get("title", "").lower() and "error" not in status:
        status = "; ".join(x for x in (status, "error by default") if x)
    msvc_rows.append(dict(
        code=code, category=cat, levels=", ".join(levels), enabled_at=msvc_enabled_at(v, levels),
        off_by_default="yes" if v["off_by_default"] else "no", status=status, level_note=note,
        introduced_in=v["introduced"], message=v["message"], doc_url=v["url"]))
msvc_by = {r["code"]: r for r in msvc_rows}

# ----------------------------------------------------------------------------- curated mapping
problems = []
map_rows = []
equiv = defaultdict(set)   # key -> set of "Compiler: x"
for ln, line in enumerate(open(MAPPING, encoding="utf-8"), 1):
    line = line.rstrip("\n")
    if not line.strip() or line.startswith("#"):
        continue
    parts = line.split("|", 7)
    if len(parts) != 8:
        problems.append(f"line {ln}: expected 8 fields, got {len(parts)}")
        continue
    cmake_id, ck, concept, gf, cf, mf, quality, notes = [p.strip() for p in parts]
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*", cmake_id):
        problems.append(f"line {ln}: bad cmake id {cmake_id!r}")
    if any(r["cmake_id"] == cmake_id for r in map_rows):
        problems.append(f"line {ln}: duplicate cmake id {cmake_id}")
    gl = [] if gf == "(none)" else gf.split()
    cl = [] if cf == "(none)" else cf.split()
    ml = [] if mf == "(none)" else mf.split()
    if ck not in CAT:
        problems.append(f"line {ln}: unknown category {ck}")
    for f in gl:
        if f not in gcc_by_pos:
            problems.append(f"line {ln}: GCC flag not in manual: {f}")
    for f in cl:
        if f not in clang_by:
            problems.append(f"line {ln}: Clang flag not in reference: {f}")
        elif clang_by[f]["kind"].startswith("no-op"):
            problems.append(f"line {ln}: Clang flag is a no-op: {f}")
    for c in ml:
        if c not in msvc_by:
            problems.append(f"line {ln}: MSVC warning not in docs: {c}")

    def gcc_info(f):
        r = gcc_by_pos.get(f)
        return r["enabled_by"] if r else "?"

    def clang_info(f):
        r = clang_by.get(f)
        return r["enabled_by"] if r else "?"

    def msvc_info(c):
        r = msvc_by.get(c)
        if not r:
            return c + " ?"
        s = f"{c} L{r['levels'].replace(', ', '/') or '?'}"
        if r["off_by_default"] == "yes":
            s += " off-by-default"
        if r["status"]:
            s += f" ({r['status']})"
        return s

    def fmt(lst, fn):
        if not lst:
            return ""
        if len(lst) == 1:
            return fn(lst[0])
        return " | ".join(f"{x}: {fn(x)}" for x in lst)

    have = [n for n, l in (("GCC", gl), ("Clang", cl), ("MSVC", ml)) if l]
    row = dict(
        id=f"W{len(map_rows) + 1:03d}", cmake_id=cmake_id, category=CAT.get(ck, ck), concept=concept,
        compilers=" + ".join(have), match_quality=quality,
        gcc_flags=" ".join(gl), gcc_enabled_by=fmt(gl, gcc_info),
        clang_flags=" ".join(cl), clang_enabled_by=fmt(cl, clang_info),
        msvc_warnings=" ".join(ml), msvc_level_and_default="; ".join(msvc_info(c) for c in ml),
        msvc_messages=" | ".join(f"{c}: {msvc_by[c]['message']}" for c in ml if c in msvc_by),
        notes=notes)
    map_rows.append(row)
    tag = f"{row['id']}"
    for f in gl:
        equiv[("gcc", f)].update([f"Clang: {x}" for x in cl] + [f"MSVC: {x}" for x in ml])
    for f in cl:
        equiv[("clang", f)].update([f"GCC: {x}" for x in gl] + [f"MSVC: {x}" for x in ml])
    for c in ml:
        equiv[("msvc", c)].update([f"GCC: {x}" for x in gl] + [f"Clang: {x}" for x in cl])


def equiv_str(key):
    s = equiv.get(key)
    if not s:
        return ""
    return "; ".join(sorted(s, key=lambda x: (x.split(":")[0], x)))


for r in gcc_rows:
    r["equivalents_from_map"] = equiv_str(("gcc", r["flag"])) or equiv_str(("gcc", r["base_flag"]))
for r in clang_rows:
    r["equivalents_from_map"] = equiv_str(("clang", r["flag"]))
first_cat = {}
for mr in map_rows:
    for c in mr["msvc_warnings"].split():
        first_cat.setdefault(c, mr["category"])
for r in msvc_rows:
    r["equivalents_from_map"] = equiv_str(("msvc", r["code"]))
    if r["code"] in first_cat:  # curated concept beats the keyword heuristic
        r["category"] = first_cat[r["code"]]

# ----------------------------------------------------------------------------- GCC <-> Clang same-name
common_rows = []
for flag in sorted(set(clang_by) & GCC_NAMES, key=str.lower):
    g = gcc_by_pos[flag]
    c = clang_by[flag]
    if c["kind"].startswith("no-op"):
        status = "accepted but does nothing in Clang"
    elif c["kind"].startswith("alias of"):
        status = "Clang alias of " + c["kind"][9:]
    else:
        status = "implemented in both"
    common_rows.append(dict(
        flag=flag, category=g["category"], clang_status=status,
        gcc_enabled_by=g["enabled_by"], clang_enabled_by=c["enabled_by"], gcc_language=g["language"],
        gcc_description=g["description"], clang_example_diagnostics=c["example_diagnostics"],
        clang_controls=c["controls"], gcc_doc_url=g["doc_url"], clang_doc_url=c["doc_url"]))

# ----------------------------------------------------------------------------- warning-control equivalence
LEVELS = [
    ("Recommended baseline", "-Wall -Wextra", "-Wall -Wextra", "/W4", "The usual project baseline. Neither -Wall nor /W4 enables every warning."),
    ("Stricter standard conformance", "-Wpedantic (-pedantic-errors to make them errors)", "-Wpedantic (-pedantic-errors)", "/permissive- (plus /Zc:* options)", "/permissive- changes language behaviour rather than only adding warnings."),
    ("Enable every warning", "(no equivalent: list flags explicitly)", "-Weverything", "/Wall", "Clang -Weverything and MSVC /Wall turn on everything, including noisy and contradictory warnings. Use them for exploring, then disable warnings selectively."),
    ("Treat all warnings as errors", "-Werror", "-Werror", "/WX", "CMake 3.24+: set the COMPILE_WARNING_AS_ERROR target property (or CMAKE_COMPILE_WARNING_AS_ERROR)."),
    ("Make one warning an error", "-Werror=<name>", "-Werror=<name>", "/we<nnnn>", ""),
    ("Disable one warning", "-Wno-<name>", "-Wno-<name>", "/wd<nnnn>", ""),
    ("Enable one off-by-default warning", "-W<name>", "-W<name>", "/w<L><nnnn> (L = level 1-4), e.g. /w44265", "MSVC: the warning is reported if L is at or below the active /W level."),
    ("Report a warning only once", "(no equivalent)", "(no equivalent)", "/wo<nnnn>", ""),
    ("Warning level", "(no levels)", "(no levels)", "/W0 /W1 /W2 /W3 /W4", "cl.exe defaults to /W1 on the command line and Visual Studio projects default to /W3. CMake no longer adds /W3 by default (policy CMP0092, CMake 3.15+). /W4 is roughly comparable to GCC/Clang -Wall -Wextra."),
    ("Disable all warnings", "-w", "-w", "/w (same as /W0)", ""),
    ("Ignore warnings from third-party headers", "-isystem <dir>", "-isystem <dir> (also --system-header-prefix=)", "/external:I <dir> /external:W0 (also /external:anglebrackets)", "CMake marks SYSTEM include directories (target_include_directories(... SYSTEM ...)) with -isystem, and with /external:I on MSVC versions that support it."),
    ("Show warnings from system headers", "-Wsystem-headers", "-Wsystem-headers", "/external:W1-4 (choose the level for external headers)", ""),
    ("Suppress warnings introduced after a compiler version", "(no equivalent)", "(no equivalent)", "/Wv:<major>[.<minor>[.<build>]]", "Useful when upgrading the toolset. Remove it once the new warnings are fixed."),
    ("Stop at the first error", "-Wfatal-errors", "-Wfatal-errors", "(no equivalent)", ""),
    ("Suppress in a code region", "#pragma GCC diagnostic push / ignored \"-W<name>\" / pop", "#pragma clang diagnostic push / ignored \"-W<name>\" / pop (also accepts #pragma GCC diagnostic)", "#pragma warning(push) / #pragma warning(disable: nnnn) / #pragma warning(pop)", "MSVC also has __pragma(warning(...)) for use inside macros."),
    ("clang-cl (Clang with the MSVC driver)", "", "clang-cl accepts the MSVC-style /W0-/W4, /Wall, /WX and /wd<nnnn> options and also clang -W<name> flags", "", "In clang-cl, prefer clang -W flags: only some MSVC warning numbers correspond to Clang diagnostics."),
]

# ----------------------------------------------------------------------------- write
os.makedirs(OUT, exist_ok=True)


ASCII = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00a0": " ",
                       "\u2026": "...", "\u2013": "-", "\u2014": "-", "\u00b6": ""})


def clean(v):
    return re.sub(r"[ \t]+", " ", v.translate(ASCII)).strip() if isinstance(v, str) else v


def write(name, rows, fields):
    rows = [{k: clean(v) for k, v in r.items()} for r in rows]
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"wrote {name:38s} {len(rows):5d} rows")


write("gcc_warnings.csv", sorted(gcc_rows, key=lambda r: (r["category"], r["flag"].lower())),
      ["flag", "category", "enabled_by", "language", "description", "equivalents_from_map", "listed_in_manual_as",
       "base_flag", "manual_section", "doc_url"])
write("clang_warnings.csv", sorted(clang_rows, key=lambda r: (r["category"], r["flag"].lower())),
      ["flag", "category", "enabled_by", "kind", "example_diagnostics", "diagnostic_count", "severities",
       "equivalents_from_map", "same_name_in_gcc", "controls", "controlled_by", "doc_url"])
write("msvc_warnings.csv", sorted(msvc_rows, key=lambda r: (r["category"], r["code"])),
      ["code", "category", "levels", "enabled_at", "off_by_default", "status", "message", "equivalents_from_map",
       "introduced_in", "level_note", "doc_url"])
write("cross_compiler_warning_map.csv", map_rows,
      ["id", "cmake_id", "category", "concept", "compilers", "match_quality", "gcc_flags", "gcc_enabled_by", "clang_flags",
       "clang_enabled_by", "msvc_warnings", "msvc_level_and_default", "msvc_messages", "notes"])
write("gcc_clang_same_name_flags.csv", common_rows,
      ["flag", "category", "clang_status", "gcc_enabled_by", "clang_enabled_by", "gcc_language", "gcc_description",
       "clang_example_diagnostics", "clang_controls", "gcc_doc_url", "clang_doc_url"])
write("warning_control_options.csv",
      [dict(purpose=a, gcc=b, clang=c, msvc=d, notes=e) for a, b, c, d, e in LEVELS],
      ["purpose", "gcc", "clang", "msvc", "notes"])

json.dump(dict(problems=problems,
               cat_counts=dict(gcc=Counter(r["category"] for r in gcc_rows),
                               clang=Counter(r["category"] for r in clang_rows),
                               msvc=Counter(r["category"] for r in msvc_rows)),
               combos=Counter(r["compilers"] for r in map_rows),
               quality=Counter(r["match_quality"] for r in map_rows)),
          open(os.path.join(os.path.dirname(PARSED), "build_report.json"), "w"), indent=1, default=dict)
print("PROBLEMS:", len(problems))
for p in problems:
    print("  ", p)
