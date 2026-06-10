"use strict";
exports.__esModule = true;
var Parsec_1 = require("../Parsec");
var K = require("../Kit");
var Kit_1 = require("../Kit");
var Unicode_1 = require("../Unicode");
var UnicodeProperty = require("../UnicodeProperty");
var AST = require("../AST");
exports.lineTerms = '\n\r\u2028\u2029';
exports.syntaxChars = '^$\\.*+?()[]{}|/';
exports.controlEscapeMap = {
    f: '\f',
    n: '\n',
    r: '\r',
    t: '\t',
    v: '\v'
};
exports.charClassEscapeTypeMap = {
    s: 'Space',
    S: 'NonSpace',
    d: 'Digit',
    D: 'NonDigit',
    w: 'Word',
    W: 'NonWord'
};
exports.baseAssertionTypeMap = {
    '\\b': 'WordBoundary',
    '\\B': 'NonWordBoundary',
    '^': 'Begin',
    $: 'End'
};
exports.groupAssertionTypeMap = {
    '?=': ['Lookahead', false],
    '?!': ['Lookahead', true],
    '?<=': ['Lookbehind', false],
    '?<!': ['Lookbehind', true]
};
exports.invCharClassEscapeTypeMap = K.invertRecord(exports.charClassEscapeTypeMap);
exports.invBaseAssertionTypeMap = K.invertRecord(exports.baseAssertionTypeMap);
exports.invGroupAssertionTypeMap = K.invertRecord(exports.groupAssertionTypeMap);
/** Parse "*,+,?" with optional non greedy mark "?" */
function parseBaseQuantifier(q) {
    var a = { type: 'Quantifier', min: 0, max: Infinity, greedy: true, range: [0, 0] };
    if (!q)
        return a;
    if (q[0] === '?') {
        a.max = 1;
    }
    else if (q[0] === '+') {
        a.min = 1;
    }
    if (q[1] === '?') {
        a.greedy = false;
    }
    return a;
}
exports.parseBaseQuantifier = parseBaseQuantifier;
function showQuantifier(n) {
    var q = '';
    if (n.min === 0 && n.max === 1) {
        q = '?';
    }
    else if (n.min === 0 && n.max === Infinity) {
        q = '*';
    }
    else if (n.min === 1 && n.max === Infinity) {
        q = '+';
    }
    else if (n.max === Infinity) {
        q = '{' + n.min + ',}';
    }
    else if (n.min === n.max) {
        q = '{' + n.min + '}';
    }
    else {
        q = '{' + n.min + ',' + n.max + '}';
    }
    if (n.greedy === false) {
        q += '?';
    }
    return q;
}
exports.showQuantifier = showQuantifier;
exports.IDCharset = {
    ID_Start: Unicode_1["default"].Binary_Property.ID_Start.union(Kit_1.Charset.fromChars('$_')),
    // ZWJ = \u200D; ZWNJ = \u200C
    ID_Continue: Unicode_1["default"].Binary_Property.ID_Continue.union(Kit_1.Charset.fromChars('$_\u200C\u200D'))
};
exports.IDRegex = new RegExp('^' + exports.IDCharset.ID_Start.toRegex().source + exports.IDCharset.ID_Continue.toRegex().source + '*$', 'u');
function asNode(type) {
    return function (v, ctx) {
        var a = v;
        if (!a.type && type) {
            a.type = type;
        }
        a.range = ctx.range;
        return a;
    };
}
exports.asNode = asNode;
var P = Parsec_1.refine();
/** Base Regex Grammar Definition */
var BaseGrammar = /** @class */ (function () {
    function BaseGrammar() {
        this.Char = P.parseBy(function (ctx) {
            var _charRegex = /[^$^\\.*+?()[{|]/y;
            var _unicodeCharRegex = /[^$^\\.*+?()[{|]/uy;
            var re = ctx.state.flags.unicode ? _unicodeCharRegex : _charRegex;
            re.lastIndex = ctx.position;
            var m = re.exec(ctx.input);
            if (m === null) {
                return { error: true, consumed: 0 };
            }
            var c = m[0];
            return { value: { type: 'Char', value: c, range: [ctx.position, ctx.position + c.length] }, consumed: c.length };
        });
        this.Dot = P.exact('.').map(function (_, ctx) { return asNode('Dot')({}, ctx); });
        this.BaseCharClassEscape = P.re(/\\([dDsSwW])/).map(function (m, ctx) {
            return asNode('CharClassEscape')({ charClass: exports.charClassEscapeTypeMap[m[1]] }, ctx);
        });
        this.RawUnicodeCharClassEscape = P.re(/\\(p)\{([^{}=]*)(?:=([^{}]*))?\}/i);
        this.UnicodeCharClassEscape = this.RawUnicodeCharClassEscape.mapE(function (m, ctx) {
            var loose = ctx.state.loose;
            var invert = m[1] === 'P';
            var name = m[2];
            var value = m[3];
            function makeError(t, range) {
                if (loose) {
                    return K.OK({ name: name, invert: invert, value: value });
                }
                return { error: { type: t, range: range } };
            }
            if (!name)
                return makeError('UnicodePropertyName', [ctx.range[0] + 2, ctx.range[1] - 1]);
            name = UnicodeProperty.aliasMap.get(name) || name;
            if (value) {
                value = UnicodeProperty.aliasMap.get(value) || value;
                if (!UnicodeProperty.RawAliasData.NonBinary_Property.hasOwnProperty(name)) {
                    return makeError('UnicodePropertyName', [ctx.range[0] + 2, ctx.range[0] + 2 + m[2].length]);
                }
                var unicodePropValues = UnicodeProperty.canonical[name];
                if (!unicodePropValues.has(value)) {
                    return makeError('UnicodePropertyValue', [ctx.range[0] + 3 + m[2].length, ctx.range[1] - 1]);
                }
                return K.OK({ name: name, value: value, invert: invert });
            }
            else {
                if (UnicodeProperty.canonical.Binary_Property.has(name)) {
                    return K.OK({ name: name, invert: invert });
                }
                else if (UnicodeProperty.canonical.General_Category.has(name)) {
                    return K.OK({ name: 'General_Category', value: name, invert: invert });
                }
                else {
                    return makeError('UnicodePropertyValue', [ctx.range[0] + 2, ctx.range[1] - 1]);
                }
            }
        }).map(function (cat, ctx) { return asNode('CharClassEscape')({ charClass: cat }, ctx); });
        this.NullCharEscape = P.re(/\\0(?=\D|$)/).map(function (_, ctx) { return asNode('Char')({ value: '\0' }, ctx); });
        this.DecimalEscape = P.alts(P.re(/\\([1-9]\d*)/).mapE(function (m, ctx) {
            var index = +m[1];
            return { value: asNode('Backref')({ index: index }, ctx) };
        }), this.NullCharEscape, P.re(/\\(0\d+)/).mapE(function (m, ctx) {
            if (ctx.state.features.legacy.octalEscape) {
                return { value: asNode('Char')({ value: String.fromCharCode(parseInt(m[1], 8)) }, ctx) };
            }
            return { error: { type: 'OctEscape', range: ctx.range } };
        }));
        /*
          Full unicode atom /^\u{1F437}+$/u == /^\uD83D\uDC37+$/u , match  "🐷🐷🐷".
          Isolated Unicode LeadSurrogate or TrailSurrogate only match char not follow or followed by Surrogate.
          But /^\u{D83D}\u{DC37}$/u never match anthing, any char specified by /\u{CodePoint}/ form always be regarded as single char even consecutive surrogates wont be merged.
        */
        this.RegExpUnicodeEscapeSequence = P.parseBy(function (ctx) {
            var unicodeMode = ctx.state.flags.unicode;
            /*
            \u LeadSurrogate \u TrailSurrogate
            /\\u(D[89AB][0-9A-F]{2})\\u(D[CDEF][0-9A-F]{2})/i
        
            \u{CodePoint} or \u Hex4Digits (include isolated Lead or Tail Surrogate)
            /\\u\{([0-9A-F]+)\}|\\u([0-9A-F]{4})/i
            */
            var re = unicodeMode
                ? /\\u(D[89AB][0-9A-F]{2})\\u(D[CDEF][0-9A-F]{2})|\\u\{([0-9A-F]+)\}|\\u([0-9A-F]{4})/iy
                : /\\u([A-F0-9]{4})/iy;
            re.lastIndex = ctx.position;
            var m = re.exec(ctx.input);
            if (m === null) {
                return { error: true, consumed: 0 };
            }
            var a = makeUnicodeEscape.apply(void 0, m.slice(1).filter(Boolean));
            if (a.error) {
                a.error.range = [ctx.position, ctx.position + m[0].length];
            }
            a.consumed = m[0].length;
            return a;
        });
        this.ID_Start = P.charset(exports.IDCharset.ID_Start);
        this.ID_Continue = P.charset(exports.IDCharset.ID_Continue);
        this.RegExpIdentifierStart = P.alts(this.ID_Start, this.RegExpUnicodeEscapeSequence.mapE(checkIDEscape(exports.IDCharset.ID_Start)));
        this.RegExpIdentifierContinue = P.alts(this.ID_Continue, this.RegExpUnicodeEscapeSequence.mapE(checkIDEscape(exports.IDCharset.ID_Continue)));
        this.RegExpIdentifierName = P.seqs(this.RegExpIdentifierStart, this.RegExpIdentifierContinue.repeat()).map(function (a) {
            return a[0] + a[1].join('');
        });
        this.CharEscape = P.alts(P.re(/\\([fnrtv])/).map(function (m) { return exports.controlEscapeMap[m[1]]; }), 
        /* ControlLetter */
        P.re(/\\c([A-Z])/i).map(function (m) { return K.Char.ctrl(m[1]); }), 
        /* HexEscapeSequence */
        P.re(/\\(x[A-F0-9][A-F0-9])/i).map(function (m) { return String.fromCharCode(parseInt('0' + m[1], 16)); }), this.RegExpUnicodeEscapeSequence, 
        /* IdentityEscape */
        P.re(/\\(.)/s).mapE(function (m, ctx) {
            var unicodeMode = ctx.state.flags.unicode;
            var c = m[1];
            if (!ctx.state.features.legacy.identityEscape && unicodeMode && !exports.syntaxChars.includes(c)) {
                return K.Err({ type: 'IdentityEscape', range: ctx.range });
            }
            else {
                return { value: c };
            }
        })).map(function (c, ctx) { return asNode('Char')({ value: c }, ctx); });
        this.CharClassEscape = P.alts(this.BaseCharClassEscape, this.UnicodeCharClassEscape);
        this.Quantifier = P.re(/(?:{(\d+)(,(\d+)?)?}|([*+?]))\??/).mapE(function (m, ctx) {
            var toQNode = function (q) { return Kit_1.OK(asNode('Quantifier')(q, ctx)); };
            if (m[4])
                return toQNode(parseBaseQuantifier(m[0]));
            var _ = m[0], mins = m[1], c = m[2], maxs = m[3];
            var r = parseBaseQuantifier();
            r.min = +mins;
            if (c === undefined) {
                r.max = r.min;
            }
            else if (maxs !== undefined) {
                r.max = +maxs;
            }
            if (r.min > r.max && !ctx.state.loose) {
                return { error: { type: 'QuantifierOutOfOrder', range: ctx.range } };
            }
            if (m[0].slice(-1) === '?') {
                r.greedy = false;
            }
            return toQNode(r);
        });
        this.BaseAssertion = P.re(/\^|\$|\\b|\\B/).map(function (m, ctx) {
            return asNode('BaseAssertion')({ kind: exports.baseAssertionTypeMap[m[0]] }, ctx);
        });
        this.GroupAssertionBehavior = P.alts.apply(P, Object.keys(exports.groupAssertionTypeMap).map(function (s) { return P.exact('(' + s); })).map(function (prefix, ctx) {
            var _a = exports.groupAssertionTypeMap[prefix.slice(1)], look = _a[0], negative = _a[1];
            ctx.state.openPairs.push(ctx.range[0]);
            return { assertion: { look: look, negative: negative } };
        });
        this.openParen = P.exact('(').stateF(function (st, ctx) {
            st.openPairs.push(ctx.range[0]);
            return st;
        });
        this.closeParen = P.alts(P.exact(')'), P.eof).mapE(function (s, ctx) {
            // Not reentrant path, it's safe to modifiy state
            var pos = ctx.state.openPairs.pop();
            if (s === undefined) {
                return { error: { type: 'ParenMismatch', range: [pos, pos] } };
            }
            return { value: s };
        });
    }
    BaseGrammar.prototype.CharClass = function () {
        return P.seqs(P.exact('^').opt(), this.CharClassRanges())
            .betweens('[', ']')
            .map(function (_a, ctx) {
            var sign = _a[0], ranges = _a[1];
            return asNode('CharClass')({ invert: !!sign, body: ranges }, ctx);
        });
    };
    BaseGrammar.prototype.CharClassRanges = function () {
        return this.CharClassAtom()
            .repeat()
            .mapE(function (ranges, ctx) {
            var _a;
            var allowCharClassEscapeInCharRange = ctx.state.features.legacy.charClassEscapeInCharRange;
            var stack = [];
            var prevHyphen = false;
            for (var _i = 0, ranges_1 = ranges; _i < ranges_1.length; _i++) {
                var r = ranges_1[_i];
                var hyphen = r.type === 'Char' && (_a = ctx.input).slice.apply(_a, r.range) === '-';
                var prev = stack[stack.length - 2];
                if (!prevHyphen || stack.length === 1 || prev.type === 'CharRange') {
                    // Case: [-a], [a-c-f] at "f"
                    prevHyphen = hyphen;
                    stack.push(r);
                    continue;
                }
                prevHyphen = hyphen;
                var begin = prev;
                var end = r;
                if (begin.type === 'CharClassEscape' || end.type === 'CharClassEscape') {
                    if (allowCharClassEscapeInCharRange) {
                        stack.push(r);
                        continue;
                    }
                    return {
                        error: {
                            type: 'CharClassEscapeInRange',
                            range: (begin.type === 'CharClassEscape' ? begin : end).range
                        }
                    };
                }
                if (K.compareFullUnicode(begin.value, end.value) > 0) {
                    if (ctx.state.loose) {
                        stack.push(end);
                        continue;
                    }
                    return {
                        error: {
                            type: 'CharRangeOutOfOrder',
                            range: [begin.range[0], end.range[1]]
                        }
                    };
                }
                stack.length -= 2; // pop hyphen and prev
                stack.push({ type: 'CharRange', begin: begin, end: end, range: [begin.range[0], end.range[1]] });
            }
            return Kit_1.OK(stack);
        });
    };
    BaseGrammar.prototype.CharClassAtom = function () {
        var specialChars = { '\\b': '\x08', '\\-': '-', '\\0': '\0', '\\B': 'B' };
        var _classAtomRegex = /\\[bB0-]|[^\\\]]/y;
        var _unicodeClassAtomRegex = new RegExp(_classAtomRegex.source, 'uy');
        return P.alts(P.parseBy(function (ctx) {
            var re = ctx.state.flags.unicode ? _unicodeClassAtomRegex : _classAtomRegex;
            re.lastIndex = ctx.position;
            var m = re.exec(ctx.input);
            if (m === null) {
                return { error: true, consumed: 0 };
            }
            var s = m[0];
            var consumed = s.length;
            var range = [ctx.position, ctx.position + consumed];
            if (s === '\\B' && !ctx.state.loose) {
                return { error: { type: 'CharClassEscapeB', range: range }, consumed: consumed };
            }
            s = specialChars[s] || s;
            return { value: { type: 'Char', value: s, range: range }, consumed: consumed };
        }), P.alts(this.CharClassEscape, this.CharEscape));
    };
    BaseGrammar.prototype.Disjunction = function () {
        // Disjunction
        function toNodeList(nodes) {
            if (nodes.length === 1) {
                return nodes[0];
            }
            else {
                return asNode('List')({ body: nodes }, { range: [nodes[0].range[0], nodes[nodes.length - 1].range[1]] });
            }
        }
        return P.seqs(this.Term()
            .many()
            .map(function (terms, ctx) { return (terms.length ? toNodeList(terms) : AST.makeEmptyNode(ctx.range[0])); }), P.seqs(P.exact('|'), this.Disjunction()).opt()).map(function (v, ctx) {
            var left = v[0], remain = v[1];
            var right = remain ? remain[1] : undefined;
            if (right) {
                var body = right.type === 'Disjunction' ? [left].concat(right.body) : [left, right];
                return asNode('Disjunction')({ body: body }, ctx);
            }
            else {
                return left;
            }
        });
    };
    return BaseGrammar;
}());
exports.BaseGrammar = BaseGrammar;
function check(re) {
    var totalGroups = AST.renumberGroups(re);
    var groupEnv = { names: [], indices: [] };
    var regexError;
    function backupEnv() {
        return { indicesLength: groupEnv.indices.length, namesLength: groupEnv.names.length };
    }
    function restoreEnv(backup) {
        groupEnv.indices.length = backup.indicesLength;
        groupEnv.names.length = backup.namesLength;
    }
    try {
        _check(re);
    }
    catch (e) {
        if (regexError) {
            return regexError;
        }
        throw e;
    }
    function _check(node) {
        AST.match(node, {
            Backref: function (n) {
                var errType;
                if (typeof n.index === 'number') {
                    if (n.index > totalGroups.count) {
                        errType = 'BackrefNotExist';
                    }
                    else if (!groupEnv.indices.includes(n.index)) {
                        errType = 'BackrefEmpty';
                    }
                }
                else {
                    if (!totalGroups.names.has(n.index)) {
                        errType = 'BackrefNotExist';
                    }
                    else if (!groupEnv.names.includes(n.index)) {
                        errType = 'BackrefEmpty';
                    }
                }
                if (errType) {
                    regexError = { type: errType, range: n.range };
                    throw null;
                }
            },
            Group: function (n) {
                _check(n.body);
                if (n.behavior.type === 'Capturing') {
                    groupEnv.indices.push(n.behavior.index);
                    if (n.behavior.name) {
                        groupEnv.names.push(n.behavior.name);
                    }
                }
            },
            GroupAssertion: function (n) {
                if (n.negative) {
                    var backup = backupEnv();
                    _check(n.body);
                    restoreEnv(backup);
                }
                else {
                    _check(n.body);
                }
            },
            Disjunction: function (n) {
                var backup = backupEnv();
                var merged = { names: groupEnv.names.slice(), indices: groupEnv.indices.slice() };
                n.body.forEach(function (a) {
                    var _a, _b;
                    _check(a);
                    (_a = merged.names).push.apply(_a, groupEnv.names.slice(backup.namesLength));
                    (_b = merged.indices).push.apply(_b, groupEnv.indices.slice(backup.indicesLength));
                    restoreEnv(backup);
                });
                groupEnv = merged;
            },
            List: function (n) {
                n.body.forEach(_check);
            },
            Repeat: function (n) {
                _check(n.body);
            },
            defaults: function (n) { }
        });
    }
}
exports.check = check;
function checkIDEscape(ch) {
    return function (c, ctx) {
        if (ch.includeChar(c)) {
            return { value: c };
        }
        else {
            return { error: { type: 'UnicodeIDEscape', range: ctx.range } };
        }
    };
}
function makeUnicodeEscape() {
    var points = [];
    for (var _i = 0; _i < arguments.length; _i++) {
        points[_i] = arguments[_i];
    }
    var codePoints = points.map(function (c) { return parseInt('0x' + c, 16); });
    var c;
    try {
        c = String.fromCodePoint.apply(String, codePoints);
        return K.OK(c);
    }
    catch (e) {
        // CodePoint out of range
        return { error: { type: 'UnicodeEscape' } };
    }
}
/**
Convert Regex Node to source string
*/
function toSource(node) {
    return AST.bottomUp(node, function (n, parent) {
        function escape(node) {
            var s = K.escapeRegex(node.value, parent && (parent.type === 'CharRange' || parent.type === 'CharClass'));
            var escapes = {
                '\f': '\\f',
                '\n': '\\n',
                '\r': '\\r',
                '\t': '\\t'
            };
            var re = /[\b\f\n\r\t\u2028\u2029\uD800-\uDBFF\uDC00-\uDFFF]/g;
            s = s.replace(re, function (c) {
                var e = escapes[c];
                if (e)
                    return e;
                return K.escapeUnicodes(c, false);
            });
            return s;
        }
        function fixStickyDecimalEscape(a) {
            return a
                .reduce(function (prev, cur) {
                var end = prev[prev.length - 1];
                if (end && /\\\d*$/.test(end) && /^\d/.test(cur)) {
                    prev.push(K.Char.hexEscape(cur[0]), cur.slice(1));
                }
                else {
                    prev.push(cur);
                }
                return prev;
            }, [])
                .join('');
        }
        return AST.match(n, {
            Char: escape,
            Dot: function (_) { return '.'; },
            CharRange: function (n) {
                return n.begin + '-' + n.end;
            },
            CharClass: function (n) {
                return '[' + (n.invert ? '^' : '') + fixStickyDecimalEscape(n.body) + ']';
            },
            CharClassEscape: function (n) {
                if (typeof n.charClass === 'string') {
                    return '\\' + exports.invCharClassEscapeTypeMap[n.charClass];
                }
                else {
                    var cat = n.charClass;
                    var p = cat.invert ? 'P' : 'p';
                    return '\\' + p + '{' + cat.name + (cat.value ? '=' + cat.value : '') + '}';
                }
            },
            Backref: function (n) {
                if (typeof n.index === 'string') {
                    return '\\k<' + n.index + '>';
                }
                else {
                    return '\\' + n.index;
                }
            },
            GroupAssertion: function (n) {
                var prefix = exports.invGroupAssertionTypeMap[[n.look, n.negative] + ''];
                return '(' + prefix + n.body + ')';
            },
            BaseAssertion: function (n) {
                return exports.invBaseAssertionTypeMap[n.kind];
            },
            Group: function (n) {
                var specifier = '';
                if (n.behavior.type === 'NonCapturing') {
                    specifier = '?:';
                }
                else if (n.behavior.type === 'Capturing' && n.behavior.name) {
                    specifier = '?<' + n.behavior.name + '>';
                }
                return '(' + specifier + n.body + ')';
            },
            Repeat: function (n) {
                return n.body + n.quantifier;
            },
            Quantifier: showQuantifier,
            List: function (n) {
                return fixStickyDecimalEscape(n.body);
            },
            Disjunction: function (n) {
                return n.body.join('|');
            }
        });
    });
}
exports.toSource = toSource;
