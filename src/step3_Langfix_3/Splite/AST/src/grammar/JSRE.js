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
var Parsec_1 = require("../Parsec");
var K = require("../Kit");
var AST = require("../AST");
var Base_1 = require("./Base");
var P = Parsec_1.refine();
/** JavaScript Regular Expression Grammar */
var JSREGrammar = /** @class */ (function (_super) {
    __extends(JSREGrammar, _super);
    function JSREGrammar() {
        var _this = _super !== null && _super.apply(this, arguments) || this;
        _this.GroupName = _this.RegExpIdentifierName.betweens('<', '>');
        _this.GroupNameBackref = P.exact('\\k')
            .thenR(_this.GroupName)
            .mapE(function (name, ctx) {
            return { value: Base_1.asNode('Backref')({ index: name }, ctx) };
        });
        return _this;
    }
    JSREGrammar.prototype.Main = function () {
        return this.Disjunction();
    };
    JSREGrammar.prototype.Term = function () {
        return P.alts(this.Assertion()
            .and(this.Quantifier.opt())
            .mapE(function (a, ctx) {
            if (a[1]) {
                return { error: { type: 'NothingToRepeat', range: ctx.range } };
            }
            return { value: a[0] };
        }), this.Repeat(), this.Quantifier.mapE(function (a, ctx) {
            return { error: { type: 'NothingToRepeat', range: ctx.range } };
        }));
    };
    JSREGrammar.prototype.Repeat = function () {
        return this.Atom()
            .and(this.Quantifier.opt())
            .map(function (a, ctx) {
            var body = a[0], quantifier = a[1];
            if (!quantifier)
                return body;
            return Base_1.asNode('Repeat')({ quantifier: quantifier, body: body }, ctx);
        });
    };
    JSREGrammar.prototype.Assertion = function () {
        return P.alts(this.BaseAssertion, P.seqs(this.GroupAssertionBehavior, this.Main(), this.closeParen).map(function (a, ctx) {
            var group = a[0].assertion;
            var body = a[1];
            group.body = body;
            return Base_1.asNode('GroupAssertion')(group, ctx);
        }));
    };
    JSREGrammar.prototype.Atom = function () {
        return P.alts(this.Char, this.Dot, this.AtomEscape(), this.CharClass(), this.Group());
    };
    JSREGrammar.prototype.AtomEscape = function () {
        return P.alts(this.DecimalEscape, this.GroupNameBackref, this.CharClassEscape, this.CharEscape);
    };
    JSREGrammar.prototype.Group = function () {
        return P.bind({ behavior: this.GroupBehavior() }, { body: this.Main() })
            .between(this.openParen, this.closeParen)
            .map(Base_1.asNode('Group'));
    };
    JSREGrammar.prototype.GroupBehavior = function () {
        return P.alts(P.exact('?:').map(function (_) { return ({ type: 'NonCapturing' }); }), P.exact('?')
            .thenR(this.GroupName)
            .opt()
            .map(function (name) { return (name ? { type: 'Capturing', index: 0, name: name } : { type: 'Capturing', index: 0 }); }));
    };
    /** This loose mode lexer is not used in strict whole parsing */
    JSREGrammar.prototype.Lexer = function () {
        var asLexeme = function (type) { return function (_, _a) {
            var range = _a.range;
            return ({ type: type, range: range });
        }; };
        var asBracket = asLexeme('CharClassBracket');
        var asParen = asLexeme('Paren');
        return P.alts(P.exact('|').map(asLexeme('VBar')), P.exact(']').map(asBracket), P.exact(')').map(asParen), P.alts(this.Char, this.Dot, this.BaseAssertion, this.AtomEscape().trys()), P.exact('[')
            .map(asBracket)
            .and(this.CharClassRanges())
            .map(function (a) { return [a[0]].concat(a[1]); }), P.exact('(')
            .map(asParen)
            .and(P.alts(P.re(/\?(:|<[^<>]*>)/)
            .slice()
            .map(function (_, ctx) { return ({ type: 'GroupBehavior', range: ctx.range }); }), P.alts.apply(P, Object.keys(Base_1.groupAssertionTypeMap).map(P.exact)).map(function (_, ctx) { return ({
            type: 'GroupAssertionBehavior',
            range: ctx.range
        }); })).opt())
            .map(function (a) { return (a[1] ? [a[0], a[1]] : a[0]); }), this.Quantifier.trys())
            .repeat()
            .map(function (v) {
            var a = [];
            for (var _i = 0, v_1 = v; _i < v_1.length; _i++) {
                var x = v_1[_i];
                if (Array.isArray(x)) {
                    a.push.apply(a, x);
                }
                else {
                    a.push(x);
                }
            }
            return a;
        });
    };
    return JSREGrammar;
}(Base_1.BaseGrammar));
exports.JSREGrammar = JSREGrammar;
exports.grammar = Parsec_1.Grammar.def(new JSREGrammar());
exports.lexer = exports.grammar.rules.Lexer;
/**
@param re RegExp source
@param flags
@param partial Whether return error on not stop at the end of string
*/
function parse(re, flags, partial) {
    if (partial === void 0) { partial = false; }
    if (re instanceof RegExp) {
        flags = flags || AST.RegexFlags.parse(re.flags);
        re = re.source;
    }
    if (!flags) {
        flags = new AST.RegexFlags();
    }
    var state = {
        flags: flags,
        openPairs: [],
        features: { legacy: {} }
    };
    var result = exports.grammar.parseWithState(re, state);
    if (!K.isResultOK(result)) {
        var u = result.error.userError;
        var p = result.error.position;
        return { error: u ? u : { type: 'SyntaxError', range: [p, p] } };
    }
    else {
        if (!partial && result.consumed !== re.length) {
            return { error: { type: 'SyntaxError', range: [result.consumed, result.consumed] } };
        }
        var regex = { expr: result.value, source: re.slice(0, result.consumed), flags: flags };
        var error = Base_1.check(regex.expr);
        if (error) {
            return { error: error };
        }
        return { value: regex };
    }
}
exports.parse = parse;
function lex(re, flags) {
    var state = {
        flags: flags,
        openPairs: [],
        loose: true,
        features: {
            legacy: {
                octalEscape: true,
                identityEscape: true,
                charClassEscapeInCharRange: true
            }
        }
    };
    var result = exports.lexer.parse(re, state);
    if (K.isResultOK(result)) {
        return result.value;
    }
    else {
        return [];
    }
}
exports.lex = lex;
