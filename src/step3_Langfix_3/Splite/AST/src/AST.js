"use strict";
exports.__esModule = true;
var K = require("./Kit");
exports.baseCharClassTuple = ['Digit', 'NonDigit', 'Word', 'NonWord', 'Space', 'NonSpace'];
exports.baseAssertionTypeTuple = ['WordBoundary', 'NonWordBoundary', 'Begin', 'End'];
var RegexFlags = /** @class */ (function () {
    function RegexFlags() {
        this.unicode = false;
        this.dotAll = false;
        this.global = false;
        this.ignoreCase = false;
        this.multiline = false;
        this.sticky = false;
        this.extended = false;
    }
    RegexFlags.parse = function (flags, strict) {
        if (strict === void 0) { strict = false; }
        var reFlag = new RegexFlags();
        var invalid = [];
        for (var _i = 0, flags_1 = flags; _i < flags_1.length; _i++) {
            var c = flags_1[_i];
            var p = RegexFlags.flagMap.get(c);
            if (p) {
                reFlag[p] = true;
            }
            else {
                invalid.push(c);
            }
        }
        if (strict) {
            if (invalid.length) {
                return { error: K.sortUnique(invalid).join('') };
            }
            else {
                return { value: reFlag };
            }
        }
        return reFlag;
    };
    RegexFlags.create = function (props) {
        var a = new RegexFlags();
        if (props) {
            Object.assign(a, props);
        }
        return a;
    };
    RegexFlags.prototype.toString = function () {
        var map = RegexFlags.invFlagMap;
        var keys = Array.from(map.keys()).sort();
        var flags = '';
        for (var _i = 0, keys_1 = keys; _i < keys_1.length; _i++) {
            var k = keys_1[_i];
            if (this[k]) {
                flags += map.get(k);
            }
        }
        return flags;
    };
    RegexFlags.flagMap = new Map([
        ['u', 'unicode'],
        ['g', 'global'],
        ['i', 'ignoreCase'],
        ['s', 'dotAll'],
        ['m', 'multiline'],
        ['y', 'sticky'],
        ['x', 'extended']
    ]);
    RegexFlags.invFlagMap = K.invertMap(RegexFlags.flagMap);
    return RegexFlags;
}());
exports.RegexFlags = RegexFlags;
function isBaseCharClass(node) {
    return node.type === 'CharClassEscape' && typeof node.charClass === 'string';
}
exports.isBaseCharClass = isBaseCharClass;
function isAssertion(node) {
    return node.type === 'BaseAssertion' || node.type === 'GroupAssertion';
}
exports.isAssertion = isAssertion;
function isEmptyNode(node) {
    if (node.type === 'List') {
        return !node.body.length;
    }
    else {
        return false;
    }
}
exports.isEmptyNode = isEmptyNode;
function makeEmptyNode(position) {
    if (position === void 0) { position = 0; }
    return { type: 'List', body: [], range: [position, position] };
}
exports.makeEmptyNode = makeEmptyNode;
var _BranchNodeTypeTuple = [
    'GroupAssertion',
    'Group',
    'Repeat',
    'List',
    'Disjunction',
    'CharClass',
    'CharRange'
];
exports.BranchNodeTypeTuple = _BranchNodeTypeTuple; // The type is only used to assert the tuple included all BranchNode types.
exports.BranchNodeTypeSet = new Set(exports.BranchNodeTypeTuple);
function isBranchNode(n) {
    return exports.BranchNodeTypeSet.has(n.type);
}
exports.isBranchNode = isBranchNode;
function match(node, clause) {
    var v = clause;
    return (v[node.type] || v.defaults)(node);
}
exports.match = match;
function fmap(node, f) {
    if (isBranchNode(node)) {
        if (node.type === 'CharRange') {
            var n = Object.create(node);
            n.begin = f(node.begin);
            n.end = f(node.end);
            return n;
        }
        else if (node.type === 'CharClass' || node.type === 'Disjunction' || node.type === 'List') {
            var n = Object.create(node);
            n.body = node.body.map(f);
            return n;
        }
        else {
            var n = Object.create(node);
            n.body = f(node.body);
            if (node.type === 'Repeat') {
                n.quantifier = f(node.quantifier);
            }
            return n;
        }
    }
    else {
        return node;
    }
}
exports.fmap = fmap;
/**
Bottom up transform node, aka Catamorphism.
*/
function bottomUp(n, f) {
    function cata(n, parent) {
        return f(fmap(n, function (a) { return cata(a, n); }), parent);
    }
    return cata(n);
}
exports.bottomUp = bottomUp;
function visit(node, visitor, parent) {
    var vf = visitor[node.type] || visitor.defaults;
    if (typeof vf !== 'function') {
        if (vf.enter) {
            vf.enter(node, parent);
        }
        down();
        if (vf.leave) {
            vf.leave(node, parent);
        }
    }
    else {
        vf(node, parent);
        down();
    }
    function down() {
        if (isBranchNode(node)) {
            if (node.type === 'CharRange') {
                visit(node.begin, visitor, node);
                visit(node.end, visitor, node);
            }
            else if (node.type === 'CharClass' || node.type === 'Disjunction' || node.type === 'List') {
                node.body.forEach(function (n) { return visit(n, visitor, node); });
            }
            else {
                visit(node.body, visitor, node);
                if (node.type === 'Repeat') {
                    visit(node.quantifier, visitor, node);
                }
            }
        }
    }
}
exports.visit = visit;
function indent(n, indent) {
    visit(n, {
        defaults: function (node) {
            node.range[0] += indent;
            node.range[1] += indent;
        }
    });
    return n;
}
exports.indent = indent;
function getGroupsInfo(re, _renumber) {
    if (_renumber === void 0) { _renumber = false; }
    var groups = { count: 0, names: new Set() };
    visit(re, {
        Group: function (n) {
            if (n.behavior.type === 'Capturing') {
                if (n.behavior.name) {
                    groups.names.add(n.behavior.name);
                }
                groups.count++;
                if (_renumber) {
                    n.behavior.index = groups.count;
                }
            }
        },
        defaults: function () { }
    });
    return groups;
}
exports.getGroupsInfo = getGroupsInfo;
function renumberGroups(re) {
    return getGroupsInfo(re, true);
}
exports.renumberGroups = renumberGroups;
