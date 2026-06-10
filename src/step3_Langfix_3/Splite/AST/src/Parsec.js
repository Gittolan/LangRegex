"use strict";
var __extends = (this && this.__extends) || (function () {
    var extendStatics = function (d, b) {
        extendStatics = Object.setPrototypeOf ||
            ({ __proto__: [] } instanceof Array && function (d, b) { d.__proto__ = b; }) ||
            function (d, b) { for (var p in b) if (b.hasOwnProperty(p)) d[p] = b[p]; };
        return extendStatics(d, b);
    };
    return function (d, b) {
        extendStatics(d, b);
        function __() { this.constructor = d; }
        d.prototype = b === null ? Object.create(b) : (__.prototype = b.prototype, new __());
    };
})();
exports.__esModule = true;
var K = require("./Kit");
var Kit_1 = require("./Kit");
var ParseCtx = /** @class */ (function () {
    function ParseCtx(input, state) {
        this.input = input;
        this.state = state;
        this.position = 0;
        // A shared and mutable range field.
        // So we can directly convert ParseCtx to TokenCtx and avoid temp object;
        this.range = [0, 0];
        this.recurMemo = new Map();
    }
    return ParseCtx;
}());
var Parser = /** @class */ (function () {
    function Parser() {
    }
    /**
    Map result value. Changing state in the map function is allowed, ensure yourself the parser is unrecoverable.
    (Why that? Because we don't have *REAL* immutable data type.)
    */
    Parser.prototype.map = function (f) {
        return MapF.compose(this, function (r, ctx) {
            if (Kit_1.isResultOK(r)) {
                return { value: f(r.value, ctx) };
            }
            else {
                return r;
            }
        });
    };
    /**
    Map result function return with UserError
    */
    Parser.prototype.mapE = function (f) {
        var p = MapF.compose(this, function (r, ctx) {
            if (Kit_1.isResultOK(r)) {
                var r2 = f(r.value, ctx);
                if (Kit_1.isResultOK(r2)) {
                    return r2;
                }
                else {
                    return {
                        error: {
                            position: ctx.range[0],
                            parser: p,
                            userError: r2.error
                        }
                    };
                }
            }
            else {
                return r;
            }
        });
        return p;
    };
    Parser.prototype.mapF = function (f) {
        return MapF.compose(this, f);
    };
    /**
    Map result UserError
    */
    Parser.prototype.mapError = function (f) {
        return MapF.compose(this, function (r) {
            if (Kit_1.isResultOK(r))
                return r;
            if (r.error.userError) {
                r.error.userError = f(r.error.userError);
            }
            return r;
        });
    };
    /**
    We had allowed changing state in map function. But this is required by recoverable parsers in alternative branches
    */
    Parser.prototype.stateF = function (f) {
        return new StateF(this, f);
    };
    Parser.prototype.slice = function () {
        return this.map(function (_, ctx) { return ctx.input.slice(ctx.range[0], ctx.range[1]); });
    };
    Parser.prototype.opt = function () {
        return new Optional(this);
    };
    Parser.prototype.trys = function () {
        return new TryParser(this);
    };
    Parser.prototype.followedBy = function (look) {
        return new Lookahead(this, look, false);
    };
    Parser.prototype.notFollowedBy = function (look) {
        return new Lookahead(this, look, true);
    };
    /** Right biased sequence */
    Parser.prototype.thenR = function (next) {
        return new Seqs([this, next]).at(1);
    };
    /** Left biased sequence */
    Parser.prototype.thenL = function (next) {
        return new Seqs([this, next]).at(0);
    };
    Parser.prototype.and = function (next) {
        return new Seqs([this, next]);
    };
    Parser.prototype.between = function (left, right) {
        return new Seqs([left, this, right]).at(1);
    };
    Parser.prototype.repeat = function (min, max) {
        if (min === void 0) { min = 0; }
        if (max === void 0) { max = Infinity; }
        return new Repeat(this, min, max);
    };
    Parser.prototype.count = function (n) {
        return this.repeat(n, n);
    };
    Parser.prototype.many = function () {
        return this.repeat();
    };
    Parser.prototype.some = function () {
        return this.repeat(1);
    };
    Parser.prototype.betweens = function (left, right) {
        return new Seqs([new Exact(left), this, new Exact(right)]).at(1);
    };
    /**
    Restricted monad bind, function f can not return Ref reference to other parsers
    */
    Parser.prototype.thenF = function (f) {
        return new ThenF(this, f);
    };
    Parser.prototype.parse = function (s, initalState) {
        var context = new ParseCtx(s, initalState);
        var result = this._parseWith(context);
        result.state = context.state;
        result.consumed = context.position;
        return result;
    };
    Parser.prototype.isNullable = function () {
        if (typeof this._nullable === 'boolean')
            return this._nullable;
        // Default true to prevent left recursion.
        Object.defineProperty(this, '_nullable', { value: true, writable: true });
        return (this._nullable = this._checkNullable());
    };
    Parser.prototype._checkNullable = function () {
        return false;
    };
    // Get Ref parser dereferenced
    Parser.prototype._getDeref = function () {
        if (this._dereferenced) {
            return this;
        }
        else {
            // To hide trivial private properties from debug inspector
            // Default true to prevent recursion
            Object.defineProperty(this, '_dereferenced', { value: true, writable: true });
            return this._deref();
        }
    };
    Parser.prototype._deref = function () {
        return this;
    };
    /**
    Get NonNullable left first set
    */
    Parser.prototype._getFirstSet = function () {
        return [this];
    };
    // Description
    Parser.prototype.desc = function () {
        return this.constructor.name;
    };
    Parser.prototype[K._inspect_] = function () {
        return this.desc();
    };
    return Parser;
}());
exports.Parser = Parser;
var FParser = /** @class */ (function (_super) {
    __extends(FParser, _super);
    function FParser(_f) {
        var _this = _super.call(this) || this;
        _this._f = _f;
        return _this;
    }
    FParser.prototype._parseWith = function (context) {
        var result = this._f(context);
        if (result.error) {
            var errorResult = {
                error: {
                    position: context.position,
                    parser: this
                }
            };
            if (typeof result.error === 'string') {
                errorResult.error.message = result.error;
            }
            else if (result.error !== true) {
                errorResult.error.userError = result.error;
            }
            return errorResult;
        }
        else {
            context.position += result.consumed;
            return { value: result.value };
        }
    };
    return FParser;
}(Parser));
exports.FParser = FParser;
var MapF = /** @class */ (function (_super) {
    __extends(MapF, _super);
    function MapF(_p, _f) {
        var _this = _super.call(this) || this;
        _this._p = _p;
        _this._f = _f;
        return _this;
    }
    MapF.compose = function (p, f) {
        if (p instanceof MapF) {
            var g_1 = p._f;
            return new MapF(p._p, function (v, ctx) { return f(g_1(v, ctx), ctx); });
        }
        return new MapF(p, f);
    };
    MapF.prototype._parseWith = function (context) {
        var position = context.position;
        var result = this._p._parseWith(context);
        var tokenCtx = context;
        context.range = [position, context.position];
        return this._f(result, tokenCtx);
    };
    // Unsafe, because we allowed changing state in map function
    MapF.prototype.thenR = function (next) {
        return this._p.thenR(next);
    };
    MapF.prototype.thenL = function (next) {
        return MapF.compose(this._p.thenL(next), this._f);
    };
    MapF.prototype._checkNullable = function () {
        return this._p.isNullable();
    };
    MapF.prototype._deref = function () {
        this._p = this._p._getDeref();
        return this;
    };
    MapF.prototype._getFirstSet = function () {
        return this._p._getFirstSet();
    };
    return MapF;
}(Parser));
var StateF = /** @class */ (function (_super) {
    __extends(StateF, _super);
    function StateF(_p, _f) {
        var _this = _super.call(this) || this;
        _this._p = _p;
        _this._f = _f;
        return _this;
    }
    StateF.prototype._parseWith = function (context) {
        var startPos = context.position;
        var result = this._p._parseWith(context);
        if (Kit_1.isResultOK(result)) {
            context.range = [startPos, context.position];
            context.state = this._f(context.state, context);
        }
        return result;
    };
    StateF.prototype._checkNullable = function () {
        return this._p.isNullable();
    };
    StateF.prototype._deref = function () {
        this._p = this._p._getDeref();
        return this;
    };
    StateF.prototype._getFirstSet = function () {
        return this._p._getFirstSet();
    };
    return StateF;
}(Parser));
exports.StateF = StateF;
/**
Restricted Monad bind, function f can not return Ref reference to other parsers, in this way we dont need to check LeftRecur in parsing
*/
var ThenF = /** @class */ (function (_super) {
    __extends(ThenF, _super);
    function ThenF(_p, _f) {
        var _this = _super.call(this) || this;
        _this._p = _p;
        _this._f = _f;
        return _this;
    }
    ThenF.prototype._parseWith = function (context) {
        var position = context.position;
        var result = this._p._parseWith(context);
        if (Kit_1.isResultOK(result)) {
            var tokenCtx = context;
            tokenCtx.range = [position, context.position];
            var nextP = this._f(result.value, tokenCtx);
            var nextResult = nextP._parseWith(context);
            return nextResult;
        }
        return result;
    };
    ThenF.prototype._deref = function () {
        this._p = this._p._getDeref();
        return this;
    };
    ThenF.prototype._getFirstSet = function () {
        return this._p.isNullable() ? [] : this._p._getFirstSet();
    };
    ThenF.prototype._checkNullable = function () {
        return this._p.isNullable();
    };
    return ThenF;
}(Parser));
exports.ThenF = ThenF;
var Optional = /** @class */ (function (_super) {
    __extends(Optional, _super);
    function Optional(_p) {
        var _this = _super.call(this) || this;
        _this._p = _p;
        return _this;
    }
    Optional.prototype._parseWith = function (context) {
        var position = context.position, state = context.state;
        var result = this._p._parseWith(context);
        if (!Kit_1.isResultOK(result) && context.position === position) {
            context.state = state;
            return { value: undefined };
        }
        return result;
    };
    Optional.prototype.isNullable = function () {
        return true;
    };
    Optional.prototype._deref = function () {
        this._p = this._p._getDeref();
        return this;
    };
    Optional.prototype._getFirstSet = function () {
        return this._p._getFirstSet();
    };
    return Optional;
}(Parser));
exports.Optional = Optional;
var TryParser = /** @class */ (function (_super) {
    __extends(TryParser, _super);
    function TryParser(_p) {
        var _this = _super.call(this) || this;
        _this._p = _p;
        return _this;
    }
    TryParser.prototype._parseWith = function (context) {
        var position = context.position, state = context.state;
        var result = this._p._parseWith(context);
        if (!Kit_1.isResultOK(result)) {
            context.position = position;
            context.state = state;
        }
        return result;
    };
    TryParser.prototype._checkNullable = function () {
        return this._p.isNullable();
    };
    TryParser.prototype._deref = function () {
        this._p = this._p._getDeref();
        return this;
    };
    TryParser.prototype._getFirstSet = function () {
        return this._p._getFirstSet();
    };
    return TryParser;
}(Parser));
exports.TryParser = TryParser;
var Lookahead = /** @class */ (function (_super) {
    __extends(Lookahead, _super);
    function Lookahead(_p, _look, _negative) {
        var _this = _super.call(this) || this;
        _this._p = _p;
        _this._look = _look;
        _this._negative = _negative;
        return _this;
    }
    Lookahead.prototype._parseWith = function (context) {
        var result = this._p._parseWith(context);
        if (Kit_1.isResultOK(result)) {
            var position = context.position, state = context.state;
            var a = this._look._parseWith(context);
            context.position = position;
            context.state = state;
            var ok = Kit_1.isResultOK(a);
            if (ok === this._negative) {
                if (ok)
                    return { error: { position: position, parser: this } };
                else
                    return a;
            }
        }
        return result;
    };
    Lookahead.prototype._checkNullable = function () {
        return this._look.isNullable();
    };
    Lookahead.prototype._deref = function () {
        this._p = this._p._getDeref();
        this._look = this._look._getDeref();
        return this;
    };
    Lookahead.prototype._getFirstSet = function () {
        return this._p._getFirstSet();
    };
    return Lookahead;
}(Parser));
exports.Lookahead = Lookahead;
var Seqs = /** @class */ (function (_super) {
    __extends(Seqs, _super);
    function Seqs(_items) {
        var _this = _super.call(this) || this;
        _this._items = _items;
        if (!_items.length)
            throw new Error('Seqs can not be empty');
        return _this;
    }
    Seqs.prototype.thenR = function (next) {
        return new Seqs(this._items.concat([next])).map(function (a) { return a[a.length - 1]; });
    };
    Seqs.prototype.at = function (n) {
        return this.map(function (a) { return a[n]; });
    };
    Seqs.prototype._parseWith = function (context) {
        var plist = this._items;
        var value = [];
        for (var i = 0; i < plist.length; i++) {
            var p = plist[i];
            var result = p._parseWith(context);
            if (Kit_1.isResultOK(result)) {
                value.push(result.value);
            }
            else {
                return result;
            }
        }
        return { value: value };
    };
    Seqs.prototype._checkNullable = function () {
        for (var _i = 0, _a = this._items; _i < _a.length; _i++) {
            var p = _a[_i];
            if (!p.isNullable())
                return false;
        }
        return true;
    };
    Seqs.prototype._deref = function () {
        for (var i = 0; i < this._items.length; i++) {
            this._items[i] = this._items[i]._getDeref();
        }
        return this;
    };
    Seqs.prototype._getFirstSet = function () {
        var all = [];
        for (var _i = 0, _a = this._items; _i < _a.length; _i++) {
            var p = _a[_i];
            var first = p._getFirstSet();
            all = all.concat(first);
            if (!p.isNullable()) {
                return all;
            }
        }
        return all;
    };
    Seqs.prototype.desc = function () {
        var seqs = this._items.map(function (p) { return p.desc(); }).join(',');
        return "Seqs(" + seqs + ")";
    };
    return Seqs;
}(Parser));
exports.Seqs = Seqs;
var Alts = /** @class */ (function (_super) {
    __extends(Alts, _super);
    function Alts(_alts) {
        var _this = _super.call(this) || this;
        _this._alts = _alts;
        if (!_alts.length)
            throw new Error('Alts can not be empty');
        return _this;
    }
    Alts.prototype._parseWith = function (context) {
        var plist = this._alts;
        var len = plist.length;
        var result;
        var i = 0;
        var position = context.position, state = context.state;
        do {
            result = plist[i]._parseWith(context);
            if (Kit_1.isResultOK(result) || context.position !== position)
                return result;
            context.position = position;
            context.state = state;
        } while (++i < len);
        return result;
    };
    Alts.prototype._checkNullable = function () {
        for (var _i = 0, _a = this._alts; _i < _a.length; _i++) {
            var p = _a[_i];
            if (p.isNullable())
                return true;
        }
        return false;
    };
    Alts.prototype._deref = function () {
        for (var i = 0; i < this._alts.length; i++) {
            this._alts[i] = this._alts[i]._getDeref();
        }
        return this;
    };
    Alts.prototype._getFirstSet = function () {
        var all = [];
        for (var _i = 0, _a = this._alts; _i < _a.length; _i++) {
            var p = _a[_i];
            var aset = p._getFirstSet();
            all = all.concat(aset);
        }
        return all;
    };
    Alts.prototype.desc = function () {
        var alts = this._alts.map(function (p) { return p.desc(); }).join(',');
        return "Alts(" + alts + ")";
    };
    return Alts;
}(Parser));
exports.Alts = Alts;
var Repeat = /** @class */ (function (_super) {
    __extends(Repeat, _super);
    function Repeat(_p, _min, _max) {
        if (_min === void 0) { _min = 0; }
        if (_max === void 0) { _max = Infinity; }
        var _this = _super.call(this) || this;
        _this._p = _p;
        _this._min = _min;
        _this._max = _max;
        return _this;
    }
    Repeat.prototype._parseWith = function (context) {
        var count = 0;
        var value = [];
        for (; count < this._max; count++) {
            var oldPosition = context.position;
            var result = this._p._parseWith(context);
            if (Kit_1.isResultOK(result)) {
                value.push(result.value);
            }
            else {
                if (context.position !== oldPosition || count < this._min) {
                    return result;
                }
                break;
            }
        }
        return { value: value };
    };
    Repeat.prototype.isNullable = function () {
        return this._min === 0;
    };
    Repeat.prototype._deref = function () {
        this._p = this._p._getDeref();
        if (this._p.isNullable()) {
            throw new Error('Repeat on nullable parser:' + this._p.desc());
        }
        return this;
    };
    Repeat.prototype._getFirstSet = function () {
        return this._p._getFirstSet();
    };
    Repeat.prototype.desc = function () {
        return this._p.desc() + ".repeat(" + this._min + "," + this._max + ")";
    };
    return Repeat;
}(Parser));
exports.Repeat = Repeat;
// @singleton
var Empty = /** @class */ (function (_super) {
    __extends(Empty, _super);
    function Empty() {
        return _super !== null && _super.apply(this, arguments) || this;
    }
    Empty.prototype._parseWith = function (context) {
        return { value: undefined };
    };
    Empty.prototype.isNullable = function () {
        return true;
    };
    return Empty;
}(Parser));
// @singleton
var EOF = /** @class */ (function (_super) {
    __extends(EOF, _super);
    function EOF() {
        return _super !== null && _super.apply(this, arguments) || this;
    }
    EOF.prototype._parseWith = function (context) {
        if (context.position === context.input.length)
            return { value: undefined };
        else
            return { error: { position: context.position, parser: this } };
    };
    return EOF;
}(Empty));
var FailParser = /** @class */ (function (_super) {
    __extends(FailParser, _super);
    function FailParser(_msg, _userError) {
        var _this = _super.call(this) || this;
        _this._msg = _msg;
        _this._userError = _userError;
        return _this;
    }
    FailParser.prototype._parseWith = function (context) {
        var a = { error: { parser: this, position: context.position, message: this._msg } };
        if (this._userError !== undefined) {
            a.error.userError = this._userError;
        }
        return a;
    };
    FailParser.prototype.isNullable = function () {
        return true;
    };
    return FailParser;
}(Parser));
var Exact = /** @class */ (function (_super) {
    __extends(Exact, _super);
    function Exact(_s) {
        var _this = _super.call(this) || this;
        _this._s = _s;
        if (!_s.length)
            throw new Error('Exact match empty make no sense, please use Parsec.empty instead!');
        return _this;
    }
    Exact.prototype._parseWith = function (context) {
        var l = this._s.length;
        var input = context.input, position = context.position;
        var s = input.slice(position, position + l);
        if (s === this._s || K.deepEqual(s, this._s)) {
            context.position += l;
            return { value: this._s };
        }
        else {
            return { error: { position: position, parser: this } };
        }
    };
    Exact.prototype.isNullable = function () {
        return false;
    };
    Exact.prototype.desc = function () {
        return "Exact(" + JSON.stringify(this._s) + ")";
    };
    return Exact;
}(Parser));
exports.Exact = Exact;
function _repeats(min, max) {
    if (min === void 0) { min = 0; }
    if (max === void 0) { max = Infinity; }
    var re = '(?:' + this.getRegexSource() + ')';
    var quantifier = '{' + min + ',' + (max === Infinity ? '' : max) + '}';
    var p = new MatchRegex(new RegExp(re + quantifier, 'u'));
    return p.map(function (m) { return m[0]; });
}
function _counts(n) {
    return this.repeats(n, n);
}
var CharsetBase = /** @class */ (function (_super) {
    __extends(CharsetBase, _super);
    function CharsetBase() {
        var _this = _super !== null && _super.apply(this, arguments) || this;
        _this.repeats = _repeats;
        _this.counts = _counts;
        return _this;
    }
    CharsetBase.prototype._parseWith = function (context) {
        var position = context.position, input = context.input;
        var cp = input.codePointAt(position);
        if (typeof cp === 'undefined') {
            return {
                error: { position: position, parser: this, message: 'EOF' }
            };
        }
        else if (this._includeCodePoint(cp)) {
            var c = String.fromCodePoint(cp);
            context.position += c.length;
            return { value: c };
        }
        else {
            return { error: { position: position, parser: this } };
        }
    };
    CharsetBase.prototype.isNullable = function () {
        return false;
    };
    CharsetBase.prototype._getDeref = function () {
        return this;
    };
    return CharsetBase;
}(Parser));
var CharsetParser = /** @class */ (function (_super) {
    __extends(CharsetParser, _super);
    function CharsetParser(_charset) {
        var _this = _super.call(this) || this;
        _this._charset = _charset;
        return _this;
    }
    CharsetParser.prototype._includeCodePoint = function (cp) {
        return this._charset.includeCodePoint(cp);
    };
    CharsetParser.prototype.getRegexSource = function () {
        return this._charset.toRegex().source;
    };
    CharsetParser.prototype.desc = function () {
        return "Charset(" + JSON.stringify(this._charset.toPattern()) + ")";
    };
    return CharsetParser;
}(CharsetBase));
exports.CharsetParser = CharsetParser;
var OneOf = /** @class */ (function (_super) {
    __extends(OneOf, _super);
    function OneOf(a) {
        var _this = _super.call(this) || this;
        _this._set = new Set(Array.from(a).map(K.Char.ord));
        return _this;
    }
    OneOf.prototype._includeCodePoint = function (cp) {
        return this._set.has(cp);
    };
    OneOf.prototype.getRegexSource = function () {
        return K.Charset.fromCodePoints(Array.from(this._set)).toRegex().source;
    };
    OneOf.prototype.desc = function () {
        return (this.constructor.name +
            ("(" + JSON.stringify(Array.from(this._set)
                .map(K.Char.chr)
                .join('')) + ")"));
    };
    return OneOf;
}(CharsetBase));
exports.OneOf = OneOf;
var NoneOf = /** @class */ (function (_super) {
    __extends(NoneOf, _super);
    function NoneOf() {
        return _super !== null && _super.apply(this, arguments) || this;
    }
    NoneOf.prototype._includeCodePoint = function (cp) {
        return !this._set.has(cp);
    };
    NoneOf.prototype.getRegexSource = function () {
        return K.Charset.fromCodePoints(Array.from(this._set))
            .inverted()
            .toRegex().source;
    };
    return NoneOf;
}(OneOf));
exports.NoneOf = NoneOf;
var MatchRegex = /** @class */ (function (_super) {
    __extends(MatchRegex, _super);
    function MatchRegex(re) {
        var _this = _super.call(this) || this;
        _this.repeats = _repeats;
        _this.counts = _counts;
        _this._rawRe = re;
        _this._re = new RegExp(re.source, re.flags.replace('y', '') + 'y');
        return _this;
    }
    MatchRegex.prototype._parseWith = function (context) {
        var input = context.input, position = context.position;
        this._re.lastIndex = position;
        var m = this._re.exec(input);
        if (m === null) {
            return { error: { position: position, parser: this } };
        }
        else {
            context.position += m[0].length;
            return { value: m };
        }
    };
    MatchRegex.prototype.slice = function () {
        return this.map(function (m) { return m[0]; });
    };
    MatchRegex.prototype._checkNullable = function () {
        return this._re.test('');
    };
    MatchRegex.prototype.getRegexSource = function () {
        return this._rawRe.source;
    };
    MatchRegex.prototype.desc = function () {
        return "Regex(" + this._rawRe.toString() + ")";
    };
    return MatchRegex;
}(Parser));
exports.MatchRegex = MatchRegex;
// @private
var Ref = /** @class */ (function (_super) {
    __extends(Ref, _super);
    function Ref(_refName) {
        var _this = _super.call(this) || this;
        _this._refName = _refName;
        return _this;
    }
    Ref.prototype.resolveRef = function (ruleMap) {
        var p = ruleMap[this._refName];
        if (!p) {
            throw new Error('Referenced rule does not exist: ' + this._refName);
        }
        this._p = p;
    };
    Ref.prototype.isNullable = function () {
        return this._p.isNullable();
    };
    Ref.prototype._getFirstSet = function () {
        return [this];
    };
    Ref.prototype._getDeref = function () {
        return this._p._getDeref();
    };
    Ref.prototype._parseWith = function () {
        var args = [];
        for (var _i = 0; _i < arguments.length; _i++) {
            args[_i] = arguments[_i];
        }
        throw new Error('Ref Parser ' + this._refName + ' should not be called');
    };
    return Ref;
}(Parser));
var LeftRecur = /** @class */ (function (_super) {
    __extends(LeftRecur, _super);
    function LeftRecur(_p) {
        var _this = _super.call(this) || this;
        _this._p = _p;
        if (_p.isNullable())
            throw new Error('LeftRecur on nullable parser:' + _p.desc());
        return _this;
    }
    LeftRecur.prototype._parseWith = function (context) {
        var recurMemo = context.recurMemo, position = context.position, state = context.state;
        var memoMap = recurMemo.get(this);
        if (!memoMap) {
            memoMap = new Map();
            recurMemo.set(this, memoMap);
        }
        var last = memoMap.get(position);
        if (last) {
            context.position = last.position;
            context.state = last.state;
            return last.result;
        }
        last = {
            position: position,
            state: state,
            result: { error: { position: position, parser: this } }
        };
        memoMap.set(position, last);
        while (true) {
            context.position = position;
            context.state = state;
            var result = this._p._parseWith(context);
            if (context.position <= last.position) {
                return last.result;
            }
            else if (!Kit_1.isResultOK(result)) {
                return result;
            }
            last.result = result;
            last.position = context.position;
        }
    };
    LeftRecur.prototype.isNullable = function () {
        return false;
    };
    LeftRecur.prototype._deref = function () {
        this._p = this._p._getDeref();
        return this;
    };
    LeftRecur.prototype._getFirstSet = function () {
        return this._p._getFirstSet();
    };
    LeftRecur.prototype.desc = function () {
        return 'Recur(' + this._p.desc() + ')';
    };
    return LeftRecur;
}(Parser));
var _objectPrototypePropertyNames = new Set(Object.getOwnPropertyNames(Object.prototype));
/**
 * Get object all available property names,include its prototype chain but exclude top Object.prototype
 */
function getDefRuleNames(a) {
    var names = [];
    var proto = a;
    while (proto && proto !== Object.prototype) {
        names = names.concat(Object.getOwnPropertyNames(proto));
        proto = Object.getPrototypeOf(proto);
    }
    names = names.filter(function (n) { return !_objectPrototypePropertyNames.has(n); });
    return K.sortUnique(names);
}
var Grammar = /** @class */ (function () {
    function Grammar(_rawDef) {
        var _this = this;
        this.parseWithState = (function (s, initalState) {
            if (initalState === void 0) { initalState = null; }
            var rules = _this.rules;
            if (rules.Main) {
                return rules.Main.parse(s, initalState);
            }
        });
        this.parse = this.parseWithState;
        var rawDef = _rawDef;
        var ruleNames = getDefRuleNames(_rawDef).filter(function (k) { return rawDef[k] instanceof Function || rawDef[k] instanceof Parser; });
        var ruleMap = Object.create(null);
        var thisObject = Object.create(null);
        var refMap = Object.create(null);
        var _loop_1 = function (k) {
            var p = rawDef[k];
            if (typeof p === 'function') {
                refMap[k] = new Ref(k);
                thisObject[k] = function () { return refMap[k]; };
            }
            else {
                thisObject[k] = p;
            }
        };
        for (var _i = 0, ruleNames_1 = ruleNames; _i < ruleNames_1.length; _i++) {
            var k = ruleNames_1[_i];
            _loop_1(k);
        }
        for (var _a = 0, ruleNames_2 = ruleNames; _a < ruleNames_2.length; _a++) {
            var k = ruleNames_2[_a];
            var df = rawDef[k];
            var p = void 0;
            if (typeof df === 'function') {
                p = df.call(thisObject);
                if (!(p instanceof Parser)) {
                    throw new TypeError("Grammar Definition clause \"" + k + "\" function must return Parser");
                }
            }
            else {
                p = df;
            }
            if (p instanceof Parser) {
                // Allow extra utility non parser property in grammar class
                ruleMap[k] = p;
            }
        }
        var refNames = Object.getOwnPropertyNames(refMap);
        for (var _b = 0, refNames_1 = refNames; _b < refNames_1.length; _b++) {
            var k = refNames_1[_b];
            refMap[k].resolveRef(ruleMap);
        }
        for (var _c = 0, ruleNames_3 = ruleNames; _c < ruleNames_3.length; _c++) {
            var k = ruleNames_3[_c];
            // Fix left recursion
            var firstSet = ruleMap[k]._getFirstSet();
            var selfRef = refMap[k];
            if (firstSet.includes(selfRef)) {
                ruleMap[k] = new LeftRecur(ruleMap[k]);
            }
        }
        for (var _d = 0, refNames_2 = refNames; _d < refNames_2.length; _d++) {
            var k = refNames_2[_d];
            refMap[k].resolveRef(ruleMap);
        }
        for (var _e = 0, ruleNames_4 = ruleNames; _e < ruleNames_4.length; _e++) {
            var k = ruleNames_4[_e];
            ruleMap[k] = ruleMap[k]._getDeref();
        }
        this.rules = ruleMap;
    }
    Grammar.def = function (rawDef) {
        return new Grammar(rawDef);
    };
    return Grammar;
}());
exports.Grammar = Grammar;
/**
We have to pre-specify these generic types due to TypeScript lacks of value polymorphism
*/
function refine() {
    var spaces = re(/\s*/);
    /**
    Parse by a custom function, it must return a consumed number in order to increase the position
    */
    function parseBy(f) {
        return new FParser(f);
    }
    function getState() {
        return parseBy(function (ctx) { return ({ value: ctx.state, consumed: 0 }); });
    }
    function re(re) {
        return new MatchRegex(re);
    }
    return {
        seqs: seqs,
        alts: alts,
        bind: bind,
        re: re,
        parseBy: parseBy,
        getState: getState,
        empty: new Empty(),
        eof: new EOF(),
        digit: re(/\d/).slice(),
        digits: re(/\d*/).slice(),
        digits1: re(/\d+/).slice(),
        hexDigit: re(/[A-F0-9]/i).slice(),
        hexDigits: re(/[A-F0-9]*/i).slice(),
        hexDigits1: re(/[A-F0-9]+/i).slice(),
        letter: re(/[A-Z]/i).slice(),
        letters: re(/[A-Z]*/i).slice(),
        letters1: re(/[A-Z]+/).slice(),
        spaces: spaces,
        spaces1: re(/\s+/),
        pure: function (a) {
            return parseBy(function (_) { return ({ value: a, consumed: 0 }); });
        },
        anyChar: new FParser(function (ctx) {
            var cp = ctx.input.codePointAt(ctx.position);
            if (typeof cp === 'undefined') {
                return { error: 'EOF', consumed: 0 };
            }
            else {
                var c = String.fromCodePoint(cp);
                return {
                    value: c,
                    consumed: c.length
                };
            }
        }),
        oneOf: function (a) {
            return new OneOf(a);
        },
        noneOf: function (a) {
            return new NoneOf(a);
        },
        exact: function (s) {
            return new Exact(s);
        },
        charset: function (ch) {
            return new CharsetParser(ch);
        },
        spaced: function (p) {
            var sp = spaces;
            return seqs(sp, p, sp).at(1);
        },
        fails: function (msg) {
            return new FailParser(msg);
        },
        failWith: function (err) {
            return new FailParser('UserError', err);
        }
    };
    function alts() {
        var parsers = [];
        for (var _i = 0; _i < arguments.length; _i++) {
            parsers[_i] = arguments[_i];
        }
        return new Alts(parsers);
    }
    function seqs() {
        var parsers = [];
        for (var _i = 0; _i < arguments.length; _i++) {
            parsers[_i] = arguments[_i];
        }
        return new Seqs(parsers);
    }
    function bind() {
        var _bindings = [];
        for (var _i = 0; _i < arguments.length; _i++) {
            _bindings[_i] = arguments[_i];
        }
        var bindings = _bindings;
        var _a = bindings.reduce(function (prev, cur) {
            prev.names = prev.names.concat(Object.keys(cur));
            prev.parsers = prev.parsers.concat(Object.values(cur));
            return prev;
        }, { names: [], parsers: [] }), names = _a.names, parsers = _a.parsers;
        var seq = new Seqs(parsers).map(function (values) {
            var a = {};
            for (var i = 0; i < names.length; i++) {
                a[names[i]] = values[i];
            }
            return a;
        });
        return seq;
    }
}
exports.refine = refine;
