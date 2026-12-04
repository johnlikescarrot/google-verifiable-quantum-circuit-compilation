# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""P4L private candidate: rank10 Gold form on the unchanged global schedule.

The qualified P4K relation plans, provider body and all source guards
remain intact. Tr(D^3) uses five paired products; the sixth pair spans
the two radical coordinates and remains mask-guarded with the root
tree. This private module has cell qualification only. Whole-scan,
decoder, postpass and production integration gates are separate.
"""
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from types import SimpleNamespace
import hashlib,importlib
import kickmix as km

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'
REPLACED_FUNCTIONS=('three_pivot_mode.Provider.emit_scan','zero_mask_scan.point_cell')
SOURCE_PINS={'additive_fft_phase_scan': 'cfbbfd64870a09e0cdd9ec15cccc5f07b0b0267d16fd404451282a8df6c1376a',
 'narrow_field130': 'f021152bc598f334d854bfba13b9f228cd6a0b751010dde10c9341203bd49bf6',
 'three_pivot_mode': 'efeb74120f435aa221cbfe60cf1350add553ec8569eb44e56f7854bd921c89d3',
 'tower_inverse': '4b3956a1e02a0e61c2daf983c9a556a5997774d012267bd4ca17c94a8463027e',
 'two_pivot_mode': 'f5441c9f2b5f7c2811a0e3b37e4eba68266a779cf4bf99b73621d43ae6b6c8f3',
 'zero_mask_scan': 'cacf6f97a639ff6b89d500e9cb9e2d427819ba461635cd6407a573d1668b53f1'}
ORIGINAL_PLAN_SHA256='e671a847f87512d2ecec43e51b9264a4591bc9b3e4f056226ca0d7d1c54ee327'

def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

from tower_inverse import apply_inplace_linear, rows_from_columns
from narrow_field130 import _selected_parity_ccz

ROWS = (2634, 288, 3404, 1152, 2056, 3088, 1280, 1536, 1024, 2048, 1, 64)
COLUMNS = (2, 32, 4, 128, 14, 16, 292, 514, 1970, 2072, 1, 70)
INVERSE_ROWS = rows_from_columns(COLUMNS)
LAMBDA = 127
AFFINE_CONSTANT = 0
GOLD_MULTIPLIER = 1


def xor_gold_from_pairs(builder, negated_coordinates, pairs, target):
    """XOR Tr(D^3) using the five Gold pairs and the exact affine remainder."""
    assert len(negated_coordinates) == 12 and len(pairs) == 5
    for product in pairs:
        builder.cx(product, target)
    for bit, source in enumerate(negated_coordinates):
        if LAMBDA >> bit & 1:
            builder.cx(source, target)
    if AFFINE_CONSTANT:
        builder.x(target)


def cell(builder, locator_value, value, mask, ladder, *, caches, target_cache=None):
    """Exact proposed cache-bearing cell with the radical pair mask-guarded.

Each cache accumulates Tr(D^3). An ending target cache must initially hold
that value and is returned coherently to zero. It predicts the fifth Gold
pair. Other cache inputs may be arbitrary. Every true paired product,
including a predicted product, retains its exact DEL_AND correction.
"""
    assert len(locator_value) == len(value) == len(mask) == 12
    assert len(ladder) == 10 and caches
    assert len(set(caches)) == len(caches)
    assert target_cache is None or target_cache in caches
    assert not set(caches) & set((*locator_value, *value, *ladder))
    active = builder.alloc_bits(1)
    builder.bit_store(active, False)
    builder.bit_store(active[0], True, control=mask)
    apply_inplace_linear(builder, locator_value, ROWS)
    builder.x(locator_value)
    for i in range(4):
        builder.init_and(locator_value[2*i], locator_value[2*i+1], ladder[i])
    if target_cache is None:
        builder.init_and(locator_value[8], locator_value[9], ladder[4])
    else:
        builder.cx(target_cache, ladder[4])
        for product in ladder[:4]:
            builder.cx(product, ladder[4])
        for bit, source in enumerate(locator_value):
            if LAMBDA >> bit & 1:
                builder.cx(source, ladder[4])
        if AFFINE_CONSTANT:
            builder.x(ladder[4])
    for cache in caches:
        xor_gold_from_pairs(builder, locator_value, ladder[:5], cache)
    builder.push_condition(active[0])
    builder.init_and(locator_value[10], locator_value[11], ladder[5])
    for i in range(3):
        builder.init_and(ladder[2*i], ladder[2*i+1], ladder[6+i])
    builder.init_and(ladder[6], ladder[7], ladder[9])
    _selected_parity_ccz(builder, ladder[9], ladder[8], [value], mask)
    builder.del_and(ladder[6], ladder[7], ladder[9])
    for i in reversed(range(3)):
        builder.del_and(ladder[2*i], ladder[2*i+1], ladder[6+i])
    builder.del_and(locator_value[10], locator_value[11], ladder[5])
    builder.pop_condition()
    for i in reversed(range(5)):
        builder.del_and(locator_value[2*i], locator_value[2*i+1], ladder[i])
    builder.x(locator_value)
    apply_inplace_linear(builder, locator_value, INVERSE_ROWS)
    builder.bit_store(active, False)
    builder.free(active)


def ending_mask_cell(builder, locator_value, value, mask, ladder, *, caches, target_cache=None):
    """Use the ending Gold parity for all cache updates when the scan mask is zero."""
    if target_cache is None:
        return cell(builder, locator_value, value, mask, ladder, caches=caches)
    assert target_cache in caches and len(set(caches)) == len(caches)
    assert len(locator_value) == len(value) == len(mask) == 12 and len(ladder) == 10
    assert not set(caches) & set((*locator_value, *value, *ladder))
    # The predecessor relation fixes target_cache = Tr(D^3) on every input.
    # A nonzero mask uses the complete previously qualified instrument.
    enabled = builder.alloc_bits(1)
    builder.bit_store(enabled, False)
    builder.bit_store(enabled[0], True, control=mask)
    builder.push_condition(enabled[0])
    cell(builder, locator_value, value, mask, ladder, caches=caches, target_cache=target_cache)
    builder.pop_condition()
    # With zero mask there is no root phase. Transfer g to the other
    # accumulators, erase the ending bit and repay the exact quadratic HMR phase.
    builder.bit_store(enabled, True)
    builder.bit_store(enabled[0], False, control=mask)
    measurement = builder.alloc_bits(1)
    builder.bit_store(measurement, False)
    builder.push_condition(enabled[0])
    for cache in caches:
        if cache != target_cache:
            builder.cx(target_cache, cache)
    builder.hmr(target_cache, measurement[0])
    apply_inplace_linear(builder, locator_value, ROWS)
    builder.x(locator_value)
    builder.push_condition(measurement[0])
    for i in range(5):
        builder.cz(locator_value[2*i], locator_value[2*i+1])
    for i, wire in enumerate(locator_value):
        if (LAMBDA >> i) & 1:
            builder.z(wire)
    assert AFFINE_CONSTANT == 0
    builder.pop_condition()
    builder.x(locator_value)
    apply_inplace_linear(builder, locator_value, INVERSE_ROWS)
    builder.pop_condition()
    builder.bit_store(measurement, False)
    builder.free(measurement)
    builder.bit_store(enabled, False)
    builder.free(enabled)

Gold=SimpleNamespace(ROWS=ROWS,LAMBDA=LAMBDA,cell=ending_mask_cell)

_RELATIONS=(
    (72, 0xf0fff0fff000f66969699969966966696969969669969ff0f0f00f0ff00f0ff0000ff00ffff),
    (80, 0x69693333a5a569690000a5a533330ff066993cc3aa5599660ff0aa55c33c0000ffffffff),
    (96, 0x30c3f30303ff3fc59a965956a9aa95959569a95959aa9a6fc0c3fcfcf3ff303ffffffff),
    (128, 0xffffffffffffffffffffffffffffffff),
    (129, 0x19aaccb4ad1e78332a99fff861d2b487e1ad34ccaae67fb4d29e0780662ab3),
    (130, 0x1a5a40154f0f154f2a9570e5803fda56b30ce97c19a643e67c3c2673296973),
    (131, 0x243af6e83a251708f71625c516f63bda9171bc5c8f6e5dbdbda2908e5c428e9),
    (132, 0x93506c55390a39f063af635a360ac9009caf9c5ac90a360f93af6caa39f539),
    (133, 0x31d04e52e4fd648049afc9d5637d1cffc9d049aae3029c804e5031d29b7d1b),
    (136, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (137, 0x19d2ad66337807cc87b33307d2e66652b4800034e1d55561d51e61aaffb4cb),
    (138, 0x19aa8cc003f0d69a40331559a596b0fc25a970c3c00cd5667c30e95a666ab3),
    (144, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (160, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (192, 0xffffffffffffffffffffffffffffffff),
    (256, 0xffffffffffffffffffffffffffffffff),
    (320, 0xffffffffffffffffffffffffffffffff),
    (352, 0x3366aa003399555566cc00aa99cc003cf0a5963cf05a6969a50f3c69a5f0c3ffffffff),
    (368, 0xffff00660f963ca5335555cca5c396f0990055335ac3960f660000990f69c3a5cc55ffff),
    (384, 0xffffffffffffffffffffffffffffffff),
    (385, 0x79e199e19fff807ffe61e661e7800334b2d552d554cb4cb4caaad2aad34b3),
    (386, 0xc3166a4300d5a980c32995bcff15a99655bf0315967cc0e9aa7f031596433f),
    (387, 0x22882376ee44efba89dc8823baefbb11c3683d690fa4f1a497c369c3a4f05af),
    (388, 0x66f09605cca53c55c35533a0690099f0960066fac3aa335acc5a3ca099f069),
    (389, 0x4b00337a9e2ae65299d2e1a84cf83487cc87b4fae6529e2ae1aa99d7cb7fb3),
    (390, 0xfcc19654c0fdaa68fcc269ab3f01aa6995ab00c1a9973cfe6a5700c1a994c3),
    (392, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (394, 0x3fffffffcf3c169a4f3c29659a697c30da6943cf3ff319aa800cd9aa95598cffd559b3),
    (396, 0x66965aaa5aaa99696966aaa5aaa59699fff0c3ccc3cc000f0fffcc3ccc3cf),
    (400, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (416, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (448, 0xffffffffffffffffffffffffffffffff),
    (512, 0xffffffffffffffffffffffffffffffff),
    (576, 0xffffffffffffffffffffffffffffffff),
    (608, 0x30c3f30303ff3fc59a965956a9aa95959569a95959aa9a6fc0c3fcfcf3ff303ffffffff),
    (624, 0xffff000f555a0fffa5553c339699cc3c66965a550f0055a500f09996ccc396663cccffff),
    (640, 0xffffffffffffffffffffffffffffffff),
    (641, 0x19aaccb4ad1e78332a99fff861d2b487e1ad34ccaae67fb4d29e0780662ab3),
    (642, 0x1a5a40154f0f154f2a9570e5803fda56b30ce97c19a643e67c3c2673296973),
    (643, 0x243af6e83a251708f71625c516f63bda9171bc5c8f6e5dbdbda2908e5c428e9),
    (644, 0x93506c55390a39f063af635a360ac9009caf9c5ac90a360f93af6caa39f539),
    (645, 0x31d04e52e4fd648049afc9d5637d1cffc9d049aae3029c804e5031d29b7d1b),
    (646, 0x3fffffffc31a964fda8330299a830fd6431aa9b03cda96701abccfe99abcf0164325567),
    (648, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (649, 0x19d2ad66337807cc87b33307d2e66652b4800034e1d55561d51e61aaffb4cb),
    (650, 0x19aa8cc003f0d69a40331559a596b0fc25a970c3c00cd5667c30e95a666ab3),
    (656, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (672, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (704, 0xffffffffffffffffffffffffffffffff),
    (768, 0xffffffffffffffffffffffffffffffff),
    (832, 0xffffffffffffffffffffffffffffffff),
    (864, 0x5a5a6666c3c36699c33c00ff5aa55aa5ff003cc36699c3c399995a5affffffffffff),
    (880, 0xffff000033cc0000cc333cc3f0f03cc3f0f0666655aa9999aa555aa569695aa59696ffff),
    (896, 0xffffffffffffffffffffffffffffffff),
    (897, 0x19b32a879e34ad079e34ad7fe64cd5781e34d2ff99b3557f99b35507e1cb2d),
    (898, 0xcc19558c3f2a59595580cc15a6b3c0ff33e6aa73c0d5a6a6aa7f33ea594c3f),
    (899, 0x24e83af691a28fbc8fbc91a3c509db164371a290f63b17dae82509c5a290437),
    (900, 0xa3963af390a509c6ca00536a06cc9faa06c3605935f0536c6f5509c0a399c5),
    (901, 0x29b36501b02afc9b1d7851cd7b1e37aa84e637ab1d7fae31b02d0367d64b65),
    (902, 0xfc3165a83302556565a8fc31aa9bccff03ce9a57ccfdaa9a9a5703ce556433),
    (904, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (906, 0x169a4f03d5598cc015598cc02965b0fc2a998cffe95a4f3c295a4f3c156673),
    (912, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (913, 0x7fffffff800052d2b3331e1e334c9e61ff802d52d2ad7f801e61ccb361e1b3332d2d),
    (928, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (960, 0xffffffffffffffffffffffffffffffff),
    (1024, 0xffffffffffffffffffffffffffffffff),
    (1088, 0xffffffffffffffffffffffffffffffff),
    (1120, 0x30c3f30303ff3fc59a965956a9aa95959569a95959aa9a6fc0c3fcfcf3ff303ffffffff),
    (1136, 0xffff000f555a0fffa5553c339699cc3c66965a550f0055a500f09996ccc396663cccffff),
    (1152, 0xffffffffffffffffffffffffffffffff),
    (1153, 0x19aaccb4ad1e78332a99fff861d2b487e1ad34ccaae67fb4d29e0780662ab3),
    (1154, 0x1a5a40154f0f154f2a9570e5803fda56b30ce97c19a643e67c3c2673296973),
    (1155, 0x243af6e83a251708f71625c516f63bda9171bc5c8f6e5dbdbda2908e5c428e9),
    (1156, 0x93506c55390a39f063af635a360ac9009caf9c5ac90a360f93af6caa39f539),
    (1157, 0x31d04e52e4fd648049afc9d5637d1cffc9d049aae3029c804e5031d29b7d1b),
    (1158, 0x3fffffffc31a964fda8330299a830fd6431aa9b03cda96701abccfe99abcf0164325567),
    (1160, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (1161, 0x19d2ad66337807cc87b33307d2e66652b4800034e1d55561d51e61aaffb4cb),
    (1162, 0x19aa8cc003f0d69a40331559a596b0fc25a970c3c00cd5667c30e95a666ab3),
    (1168, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (1184, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (1216, 0xffffffffffffffffffffffffffffffff),
    (1280, 0xffffffffffffffffffffffffffffffff),
    (1344, 0xffffffffffffffffffffffffffffffff),
    (1376, 0x3366aa003399555566cc00aa99cc003cf0a5963cf05a6969a50f3c69a5f0c3ffffffff),
    (1392, 0xffff00660f963ca5335555cca5c396f0990055335ac3960f660000990f69c3a5cc55ffff),
    (1408, 0xffffffffffffffffffffffffffffffff),
    (1409, 0x79e199e19fff807ffe61e661e7800334b2d552d554cb4cb4caaad2aad34b3),
    (1410, 0xc3166a4300d5a980c32995bcff15a99655bf0315967cc0e9aa7f031596433f),
    (1411, 0x22882376ee44efba89dc8823baefbb11c3683d690fa4f1a497c369c3a4f05af),
    (1412, 0x66f09605cca53c55c35533a0690099f0960066fac3aa335acc5a3ca099f069),
    (1413, 0x4b00337a9e2ae65299d2e1a84cf83487cc87b4fae6529e2ae1aa99d7cb7fb3),
    (1414, 0xfcc19654c0fdaa68fcc269ab3f01aa6995ab00c1a9973cfe6a5700c1a994c3),
    (1416, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (1418, 0x3fffffffcf3c169a4f3c29659a697c30da6943cf3ff319aa800cd9aa95598cffd559b3),
    (1420, 0x66965aaa5aaa99696966aaa5aaa59699fff0c3ccc3cc000f0fffcc3ccc3cf),
    (1424, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (1440, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (1472, 0xffffffffffffffffffffffffffffffff),
    (1536, 0xffffffffffffffffffffffffffffffff),
    (1600, 0xffffffffffffffffffffffffffffffff),
    (1632, 0x30c3f30303ff3fc59a965956a9aa95959569a95959aa9a6fc0c3fcfcf3ff303ffffffff),
    (1648, 0xffff000f555a0fffa5553c339699cc3c66965a550f0055a500f09996ccc396663cccffff),
    (1664, 0xffffffffffffffffffffffffffffffff),
    (1665, 0x19aaccb4ad1e78332a99fff861d2b487e1ad34ccaae67fb4d29e0780662ab3),
    (1666, 0x1a5a40154f0f154f2a9570e5803fda56b30ce97c19a643e67c3c2673296973),
    (1667, 0x243af6e83a251708f71625c516f63bda9171bc5c8f6e5dbdbda2908e5c428e9),
    (1668, 0x93506c55390a39f063af635a360ac9009caf9c5ac90a360f93af6caa39f539),
    (1669, 0x31d04e52e4fd648049afc9d5637d1cffc9d049aae3029c804e5031d29b7d1b),
    (1670, 0x3fffffffc31a964fda8330299a830fd6431aa9b03cda96701abccfe99abcf0164325567),
    (1672, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (1673, 0x19d2ad66337807cc87b33307d2e66652b4800034e1d55561d51e61aaffb4cb),
    (1674, 0x19aa8cc003f0d69a40331559a596b0fc25a970c3c00cd5667c30e95a666ab3),
    (1680, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (1696, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (1728, 0xffffffffffffffffffffffffffffffff),
    (1792, 0xffffffffffffffffffffffffffffffff),
    (1856, 0xffffffffffffffffffffffffffffffff),
    (1888, 0x3369a53c0faa660033965a3c0f55993cf0aa99ff3396a53cf0556600cc96a5ffffffff),
    (1904, 0xffff000f55a56696ccc36696ccc3fff055a56696333c000f55a5fff0aa5a9969333cffff),
    (1920, 0xffffffffffffffffffffffffffffffff),
    (1921, 0x3499ad1e2af84c99d2804b78331e557fb499d2e1aaf83319ad7fcb784ce1d5),
    (1922, 0x851cb921ef89d3b5d3b5ef8b46df7ae07613b5d2e37920badf451c87b5d0761),
    (1923, 0x22222222eeef111023dddc22ef10ef11dddddddd1110eeee23dddc22ef10ef1),
    (1924, 0x50a63936c9cf5fa6c9cf5fa050a6393c636a0afafa036c6505fc93939c95f5),
    (1925, 0x4b0307b2e1a9ad19ad1ae1acf84fb4f84b04f84d1e51ad1e52e2e1acf8484b),
    (1926, 0xd9431a8fe9b3d5958c29b025432680cfe9b3d5bf26bce55abcd97f158c29b),
    (1928, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (1929, 0x2ae1b37834ffd299b307aa9e52e634805561b307cb7fd2e63378551e5299cb),
    (1930, 0x3fffffffd6a58cc019aabc30d6a5b33fe6557c30e66a83f0e965b300199543f0d69a73),
    (1936, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (1952, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (1984, 0xffffffffffffffffffffffffffffffff),
    (2048, 0xffffffffffffffffffffffffffffffff),
    (2112, 0xffffffffffffffffffffffffffffffff),
    (2144, 0x30c3f30303ff3fc59a965956a9aa95959569a95959aa9a6fc0c3fcfcf3ff303ffffffff),
    (2160, 0xffff000f555a0fffa5553c339699cc3c66965a550f0055a500f09996ccc396663cccffff),
    (2176, 0xffffffffffffffffffffffffffffffff),
    (2177, 0x19aaccb4ad1e78332a99fff861d2b487e1ad34ccaae67fb4d29e0780662ab3),
    (2178, 0x1a5a40154f0f154f2a9570e5803fda56b30ce97c19a643e67c3c2673296973),
    (2179, 0x243af6e83a251708f71625c516f63bda9171bc5c8f6e5dbdbda2908e5c428e9),
    (2180, 0x93506c55390a39f063af635a360ac9009caf9c5ac90a360f93af6caa39f539),
    (2181, 0x31d04e52e4fd648049afc9d5637d1cffc9d049aae3029c804e5031d29b7d1b),
    (2182, 0x3fffffffc31a964fda8330299a830fd6431aa9b03cda96701abccfe99abcf0164325567),
    (2184, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (2185, 0x19d2ad66337807cc87b33307d2e66652b4800034e1d55561d51e61aaffb4cb),
    (2186, 0x19aa8cc003f0d69a40331559a596b0fc25a970c3c00cd5667c30e95a666ab3),
    (2192, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (2208, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (2240, 0xffffffffffffffffffffffffffffffff),
    (2304, 0xffffffffffffffffffffffffffffffff),
    (2368, 0xffffffffffffffffffffffffffffffff),
    (2400, 0x3366aa003399555566cc00aa99cc003cf0a5963cf05a6969a50f3c69a5f0c3ffffffff),
    (2416, 0xffff00660f963ca5335555cca5c396f0990055335ac3960f660000990f69c3a5cc55ffff),
    (2432, 0xffffffffffffffffffffffffffffffff),
    (2433, 0x79e199e19fff807ffe61e661e7800334b2d552d554cb4cb4caaad2aad34b3),
    (2434, 0xc3166a4300d5a980c32995bcff15a99655bf0315967cc0e9aa7f031596433f),
    (2435, 0x22882376ee44efba89dc8823baefbb11c3683d690fa4f1a497c369c3a4f05af),
    (2436, 0x66f09605cca53c55c35533a0690099f0960066fac3aa335acc5a3ca099f069),
    (2437, 0x4b00337a9e2ae65299d2e1a84cf83487cc87b4fae6529e2ae1aa99d7cb7fb3),
    (2438, 0xfcc19654c0fdaa68fcc269ab3f01aa6995ab00c1a9973cfe6a5700c1a994c3),
    (2440, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (2442, 0x3fffffffcf3c169a4f3c29659a697c30da6943cf3ff319aa800cd9aa95598cffd559b3),
    (2444, 0x66965aaa5aaa99696966aaa5aaa59699fff0c3ccc3cc000f0fffcc3ccc3cf),
    (2448, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (2464, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (2496, 0xffffffffffffffffffffffffffffffff),
    (2560, 0xffffffffffffffffffffffffffffffff),
    (2624, 0xffffffffffffffffffffffffffffffff),
    (2656, 0x30c3f30303ff3fc59a965956a9aa95959569a95959aa9a6fc0c3fcfcf3ff303ffffffff),
    (2672, 0xffff000f555a0fffa5553c339699cc3c66965a550f0055a500f09996ccc396663cccffff),
    (2688, 0xffffffffffffffffffffffffffffffff),
    (2689, 0x19aaccb4ad1e78332a99fff861d2b487e1ad34ccaae67fb4d29e0780662ab3),
    (2690, 0x1a5a40154f0f154f2a9570e5803fda56b30ce97c19a643e67c3c2673296973),
    (2691, 0x243af6e83a251708f71625c516f63bda9171bc5c8f6e5dbdbda2908e5c428e9),
    (2692, 0x93506c55390a39f063af635a360ac9009caf9c5ac90a360f93af6caa39f539),
    (2693, 0x31d04e52e4fd648049afc9d5637d1cffc9d049aae3029c804e5031d29b7d1b),
    (2694, 0x3fffffffc31a964fda8330299a830fd6431aa9b03cda96701abccfe99abcf0164325567),
    (2696, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (2697, 0x19d2ad66337807cc87b33307d2e66652b4800034e1d55561d51e61aaffb4cb),
    (2698, 0x19aa8cc003f0d69a40331559a596b0fc25a970c3c00cd5667c30e95a666ab3),
    (2704, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (2720, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (2752, 0xffffffffffffffffffffffffffffffff),
    (2816, 0xffffffffffffffffffffffffffffffff),
    (2880, 0xffffffffffffffffffffffffffffffff),
    (2912, 0x5a5a6666c3c36699c33c00ff5aa55aa5ff003cc36699c3c399995a5affffffffffff),
    (2928, 0xffff000033cc0000cc333cc3f0f03cc3f0f0666655aa9999aa555aa569695aa59696ffff),
    (2944, 0xffffffffffffffffffffffffffffffff),
    (2945, 0x19b32a879e34ad079e34ad7fe64cd5781e34d2ff99b3557f99b35507e1cb2d),
    (2946, 0xcc19558c3f2a59595580cc15a6b3c0ff33e6aa73c0d5a6a6aa7f33ea594c3f),
    (2947, 0x24e83af691a28fbc8fbc91a3c509db164371a290f63b17dae82509c5a290437),
    (2948, 0xa3963af390a509c6ca00536a06cc9faa06c3605935f0536c6f5509c0a399c5),
    (2949, 0x29b36501b02afc9b1d7851cd7b1e37aa84e637ab1d7fae31b02d0367d64b65),
    (2950, 0xfc3165a83302556565a8fc31aa9bccff03ce9a57ccfdaa9a9a5703ce556433),
    (2952, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (2954, 0x169a4f03d5598cc015598cc02965b0fc2a998cffe95a4f3c295a4f3c156673),
    (2960, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (2961, 0x7fffffff800052d2b3331e1e334c9e61ff802d52d2ad7f801e61ccb361e1b3332d2d),
    (2976, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (3008, 0xffffffffffffffffffffffffffffffff),
    (3072, 0xffffffffffffffffffffffffffffffff),
    (3136, 0xffffffffffffffffffffffffffffffff),
    (3168, 0x30c3f30303ff3fc59a965956a9aa95959569a95959aa9a6fc0c3fcfcf3ff303ffffffff),
    (3184, 0xffff000f555a0fffa5553c339699cc3c66965a550f0055a500f09996ccc396663cccffff),
    (3200, 0xffffffffffffffffffffffffffffffff),
    (3201, 0x19aaccb4ad1e78332a99fff861d2b487e1ad34ccaae67fb4d29e0780662ab3),
    (3202, 0x1a5a40154f0f154f2a9570e5803fda56b30ce97c19a643e67c3c2673296973),
    (3203, 0x243af6e83a251708f71625c516f63bda9171bc5c8f6e5dbdbda2908e5c428e9),
    (3204, 0x93506c55390a39f063af635a360ac9009caf9c5ac90a360f93af6caa39f539),
    (3205, 0x31d04e52e4fd648049afc9d5637d1cffc9d049aae3029c804e5031d29b7d1b),
    (3206, 0x3fffffffc31a964fda8330299a830fd6431aa9b03cda96701abccfe99abcf0164325567),
    (3208, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (3209, 0x19d2ad66337807cc87b33307d2e66652b4800034e1d55561d51e61aaffb4cb),
    (3210, 0x19aa8cc003f0d69a40331559a596b0fc25a970c3c00cd5667c30e95a666ab3),
    (3216, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (3232, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (3264, 0xffffffffffffffffffffffffffffffff),
    (3328, 0xffffffffffffffffffffffffffffffff),
    (3392, 0xffffffffffffffffffffffffffffffff),
    (3424, 0x3366aa003399555566cc00aa99cc003cf0a5963cf05a6969a50f3c69a5f0c3ffffffff),
    (3440, 0xffff00660f963ca5335555cca5c396f0990055335ac3960f660000990f69c3a5cc55ffff),
    (3456, 0xffffffffffffffffffffffffffffffff),
    (3457, 0x79e199e19fff807ffe61e661e7800334b2d552d554cb4cb4caaad2aad34b3),
    (3458, 0xc3166a4300d5a980c32995bcff15a99655bf0315967cc0e9aa7f031596433f),
    (3459, 0x22882376ee44efba89dc8823baefbb11c3683d690fa4f1a497c369c3a4f05af),
    (3460, 0x66f09605cca53c55c35533a0690099f0960066fac3aa335acc5a3ca099f069),
    (3461, 0x4b00337a9e2ae65299d2e1a84cf83487cc87b4fae6529e2ae1aa99d7cb7fb3),
    (3462, 0xfcc19654c0fdaa68fcc269ab3f01aa6995ab00c1a9973cfe6a5700c1a994c3),
    (3464, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (3466, 0x3fffffffcf3c169a4f3c29659a697c30da6943cf3ff319aa800cd9aa95598cffd559b3),
    (3468, 0x66965aaa5aaa99696966aaa5aaa59699fff0c3ccc3cc000f0fffcc3ccc3cf),
    (3472, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (3488, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (3520, 0xffffffffffffffffffffffffffffffff),
    (3584, 0xffffffffffffffffffffffffffffffff),
    (3648, 0xffffffffffffffffffffffffffffffff),
    (3680, 0x30c3f30303ff3fc59a965956a9aa95959569a95959aa9a6fc0c3fcfcf3ff303ffffffff),
    (3696, 0xffff000f555a0fffa5553c339699cc3c66965a550f0055a500f09996ccc396663cccffff),
    (3712, 0xffffffffffffffffffffffffffffffff),
    (3713, 0x19aaccb4ad1e78332a99fff861d2b487e1ad34ccaae67fb4d29e0780662ab3),
    (3714, 0x1a5a40154f0f154f2a9570e5803fda56b30ce97c19a643e67c3c2673296973),
    (3715, 0x243af6e83a251708f71625c516f63bda9171bc5c8f6e5dbdbda2908e5c428e9),
    (3716, 0x93506c55390a39f063af635a360ac9009caf9c5ac90a360f93af6caa39f539),
    (3717, 0x31d04e52e4fd648049afc9d5637d1cffc9d049aae3029c804e5031d29b7d1b),
    (3718, 0x3fffffffc31a964fda8330299a830fd6431aa9b03cda96701abccfe99abcf0164325567),
    (3720, 0xff00ff00ff00ff00ff00ff00ff00ffff00ff00ff00ff00ff00ff00ff00ff),
    (3721, 0x19d2ad66337807cc87b33307d2e66652b4800034e1d55561d51e61aaffb4cb),
    (3722, 0x19aa8cc003f0d69a40331559a596b0fc25a970c3c00cd5667c30e95a666ab3),
    (3728, 0xffff0000ffff0000ffff0000ffffffff0000ffff0000ffff0000ffff),
    (3744, 0xffffffff00000000ffffffffffffffff00000000ffffffff),
    (3776, 0xffffffffffffffffffffffffffffffff),
    (3840, 0xffffffffffffffffffffffffffffffff),
    (3904, 0xffffffffffffffffffffffffffffffff),
    (3968, 0xffffffffffffffffffffffffffffffff),
)
_PLAN_IDS={13: (3, 14, 13, 1, 12, 0, 4, 5, 9, 2, 8, 7, 6, 15, 16, 19, 31, 30, 29, 20, 17, 26, 21, 23, 24, 22, 25,
      28, 32, 33, 36, 48, 47, 46, 37, 38, 43, 34, 41, 40, 39, 44, 45, 49, 50, 53, 65, 64, 51, 62, 54, 60,
      55, 58, 57, 56, 59, 61, 66, 67, 70, 82, 81, 80, 71, 72, 77, 68, 75, 74, 73, 78, 79, 83, 84, 87, 99,
      98, 97, 88, 85, 94, 89, 91, 92, 90, 93, 96, 100, 101, 104, 116, 115, 114, 105, 106, 111, 102, 109,
      108, 107, 112, 113, 117, 118, 121, 133, 132, 131, 119, 122, 128, 127, 125, 126, 124, 123, 129, 134,
      135, 138, 150, 149, 148, 139, 140, 145, 136, 143, 142, 141, 146, 147, 151, 152, 155, 167, 166, 165,
      156, 153, 162, 157, 159, 160, 158, 161, 164, 168, 169, 172, 184, 183, 182, 173, 174, 179, 170, 177,
      176, 175, 180, 181, 185, 186, 189, 201, 200, 187, 198, 190, 196, 191, 194, 193, 192, 195, 197, 202,
      203, 206, 218, 217, 216, 207, 208, 213, 204, 211, 210, 209, 214, 215, 219, 220, 223, 235, 234, 233,
      224, 221, 230, 225, 227, 228, 226, 229, 232, 236, 237, 240, 252, 251, 250, 241, 242, 247, 238, 245,
      244, 243, 248, 249, 253, 254, 255),
 14: (3, 14, 13, 1, 12, 0, 4, 5, 9, 2, 8, 7, 6, 10, 15, 16, 19, 31, 30, 29, 20, 17, 26, 21, 23, 24, 22,
      25, 28, 32, 18, 33, 36, 48, 47, 46, 37, 38, 43, 34, 41, 40, 39, 44, 45, 49, 35, 50, 53, 65, 64, 51,
      62, 54, 60, 55, 58, 57, 56, 59, 61, 66, 52, 67, 70, 82, 81, 80, 71, 72, 77, 68, 75, 74, 73, 78, 79,
      83, 69, 84, 87, 99, 98, 97, 88, 85, 94, 89, 91, 92, 90, 93, 96, 100, 86, 101, 104, 116, 115, 114,
      105, 106, 111, 102, 109, 108, 107, 112, 113, 117, 103, 118, 121, 133, 132, 131, 119, 122, 128, 127,
      125, 126, 124, 123, 129, 134, 120, 135, 138, 150, 149, 148, 139, 140, 145, 136, 143, 142, 141, 146,
      147, 151, 137, 152, 155, 167, 166, 165, 156, 153, 162, 157, 159, 160, 158, 161, 164, 168, 154, 169,
      172, 184, 183, 182, 173, 174, 179, 170, 177, 176, 175, 180, 181, 185, 171, 186, 189, 201, 200, 187,
      198, 190, 196, 191, 194, 193, 192, 195, 197, 202, 188, 203, 206, 218, 217, 216, 207, 208, 213, 204,
      211, 210, 209, 214, 215, 219, 205, 220, 223, 235, 234, 233, 224, 221, 230, 225, 227, 228, 226, 229,
      232, 236, 222, 237, 240, 252, 251, 250, 241, 242, 247, 238, 245, 244, 243, 248, 249, 253, 239, 254,
      255),
 15: (3, 14, 13, 1, 12, 0, 4, 5, 9, 2, 8, 7, 6, 10, 11, 15, 16, 19, 31, 30, 29, 20, 17, 26, 21, 23, 24,
      22, 25, 28, 32, 18, 27, 33, 36, 48, 47, 46, 37, 38, 43, 34, 41, 40, 39, 44, 45, 49, 35, 42, 50, 53,
      65, 64, 51, 62, 54, 60, 55, 58, 57, 56, 59, 61, 66, 52, 63, 67, 70, 82, 81, 80, 71, 72, 77, 68, 75,
      74, 73, 78, 79, 83, 69, 76, 84, 87, 99, 98, 97, 88, 85, 94, 89, 91, 92, 90, 93, 96, 100, 86, 95,
      101, 104, 116, 115, 114, 105, 106, 111, 102, 109, 108, 107, 112, 113, 117, 103, 110, 118, 121, 133,
      132, 131, 119, 122, 128, 127, 125, 126, 124, 123, 129, 134, 120, 130, 135, 138, 150, 149, 148, 139,
      140, 145, 136, 143, 142, 141, 146, 147, 151, 137, 144, 152, 155, 167, 166, 165, 156, 153, 162, 157,
      159, 160, 158, 161, 164, 168, 154, 163, 169, 172, 184, 183, 182, 173, 174, 179, 170, 177, 176, 175,
      180, 181, 185, 171, 178, 186, 189, 201, 200, 187, 198, 190, 196, 191, 194, 193, 192, 195, 197, 202,
      188, 199, 203, 206, 218, 217, 216, 207, 208, 213, 204, 211, 210, 209, 214, 215, 219, 205, 212, 220,
      223, 235, 234, 233, 224, 221, 230, 225, 227, 228, 226, 229, 232, 236, 222, 231, 237, 240, 252, 251,
      250, 241, 242, 247, 238, 245, 244, 243, 248, 249, 253, 239, 246, 254, 255)}

@cache
def _certificate():
    """Universal all-coefficient identity: zero moments through degree105."""
    F = km.GF2Field(12)
    assert F.degree == 12 and F.modulus == 4179
    def trace(value):
        result = 0
        for _ in range(12):
            result ^= value
            value = F.mul(value, value)
        assert result in (0, 1)
        return result
    for x in range(4096):
        y = sum(((row & x).bit_count() & 1) << i for i, row in enumerate(ROWS))
        q = trace(F.mul(1, F.mul(x, F.mul(x, x))))
        actual = ((896 & y).bit_count() & 1)
        actual ^= sum(((y >> (2*i)) & 1) * ((y >> (2*i+1)) & 1) for i in range(5)) & 1
        assert actual == q
    rows = []
    for first, support in _RELATIONS:
        points = []
        while support:
            low = support & -support
            points.append(first + low.bit_length()-1)
            support ^= low
        assert points and points == sorted(set(points)) and min(points) >= 72 and max(points) < 4096
        rows.append(dict(first=points[0], last=points[-1], target=points[-1], support_points=points))
    powers = {}
    for point in sorted({p for row in rows for p in row['support_points']}):
        row = [1]
        for _ in range(105):
            row.append(F.mul(row[-1], point))
        powers[point] = row
    for row in rows:
        moments = [0]*106
        for point in row['support_points']:
            for exponent, value in enumerate(powers[point]):
                moments[exponent] ^= value
        assert not any(moments), 'An invalid relation must not emit a circuit'
    plans = []
    for budget, indices in _PLAN_IDS.items():
        selected = [rows[i] for i in indices]
        assert len({r['target'] for r in selected}) == len(selected)
        assert {p for row in selected for p in row['support_points']} == set(range(72,4096))
        events = []
        for row in selected:
            events.extend([(row['first'],1),(row['last']+1,-1)])
        live = peak = 0
        for _,delta in sorted(events):
            live += delta;peak = max(peak,live)
        assert live == 0 and peak == budget
        assert len(selected) == {13:226,14:241,15:256}[budget]
        plans.append(dict(cache_budget=budget, relation_count=len(selected),
                          measured_peak_live_caches=peak,relations=selected))
    return dict(status='PASS_GLOBAL_ZERO_MOMENT_GOLD_PLAN',
                coordinate_rows=ROWS,pair_sum_linear_remainder=LAMBDA,plans=plans)

# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# This source is inserted before the frozen Schedule definition.

@cache
def gold_phase_terms():
    field = km.GF2Field(12)
    def gold(x):
        v = field.mul(x, field.mul(x,x))
        a = 0
        for _ in range(12):
            a ^= v
            v = field.mul(v,v)
        assert a in (0,1)
        return a
    linear = [i for i in range(12) if gold(1<<i)]
    pairs = [(i,j) for i in range(12) for j in range(i)
             if gold((1<<i)^(1<<j)) ^ gold(1<<i) ^ gold(1<<j)]
    for v in range(4096):
        candidate = sum((v>>i)&1 for i in linear) + sum(((v>>i)&(v>>j)&1) for i,j in pairs)
        assert (candidate&1) == gold(v)
    return linear,pairs


class SkippedGold:
    """One pending zero-mask omission per distinct first-ending relation."""
    def __init__(self, builder, schedule):
        self.schedule = schedule
        self.due = {}
        self.pending = {}
        self.skip = {}
        self.groups = {}
        self.recovery_count = self.eligible = self.paid = 0
        for i, participants in schedule.support.items():
            if i not in schedule.last:
                j = min(schedule.plan['relations'][r]['last'] for r in participants)
                assert i < j and schedule.last[j] in participants
                self.due[i] = j
                if j not in self.pending:
                    self.pending[j] = builder.alloc_bits(1)
                    builder.bit_store(self.pending[j],False)
                self.groups.setdefault(j,[]).append(i)
                self.eligible += 1

    def enter_point(self,builder,p,mask):
        # The owner's nonempty-mask test and the new flag read the same register.
        run = builder.alloc_bits(1)
        builder.bit_store(run,True)
        if p not in self.schedule.last:
            skip = self.skip[p] = builder.alloc_bits(1)
            builder.bit_store(skip,True)
            builder.bit_store(skip[0],False,control=mask)
            pending = self.pending[self.due[p]]
            builder.bit_store(skip[0],False,control=pending[0])
            builder.bit_store(pending[0],True,control=skip[0])
            builder.bit_store(run[0],False,control=skip[0])
        else:
            for i in self.groups.get(p,()):
                builder.bit_store(run[0],False,control=self.skip[i][0])
        builder.push_condition(run[0])
        return run

    def leave_point(self,builder,p,run,d,k,mask,ladder,participants,target):
        builder.pop_condition()
        indices = self.groups.get(p,())
        if indices:
            assert target is not None
            restore = builder.alloc_bits(1)
            measured = builder.alloc_bits(1)
            clear = builder.alloc_bits(1)
            builder.bit_store(restore,True)
            builder.bit_store(restore[0],False,control=run[0])
            builder.bit_store(measured,False)
            builder.push_condition(restore[0])
            # The full five products finish all ordinary accumulator updates.
            # The ending bit now contains precisely the omitted Gold.
            cell(builder,d,k,mask,ladder,caches=participants,target_cache=None)
            for i in indices:
                builder.push_condition(self.skip[i][0])
                for ordinal in self.schedule.support[i]:
                    q = self.schedule.caches[ordinal]
                    if q != target:
                        builder.cx(target,q)
                builder.pop_condition()
            builder.hmr(target,measured[0])
            builder.bit_store(self.pending[p],False)
            builder.pop_condition()
            # Reuse each indicator as its HMR debt until the final Clifford sweep.
            builder.bit_store(clear,True)
            builder.bit_store(clear[0],False,control=measured[0])
            for i in indices:
                builder.bit_store(self.skip[i][0],False,control=clear[0])
            for bits in (clear,measured,restore):
                builder.bit_store(bits,False)
                builder.free(bits)
            self.recovery_count += 1
        builder.bit_store(run,False)
        builder.free(run)

    def pay(self,builder,scan,D):
        assert len(self.skip)==self.eligible and self.recovery_count==len(self.groups)
        linear,pairs=gold_phase_terms()
        scan.emit_basis(builder,D)
        for coset in scan.fft_geometry()['cosets']:
            batch=[i for i in range(coset,coset+32) if i in self.skip]
            if not batch:
                continue
            scan.emit_coset_view(builder,D,coset)
            for i in batch:
                debt=self.skip[i]
                word=D[i^coset]
                builder.push_condition(debt[0])
                for bit in linear:
                    builder.z(word[bit])
                for a,b in pairs:
                    builder.cz(word[a],word[b])
                builder.pop_condition()
                builder.bit_store(debt,False)
                builder.free(debt)
                self.paid+=1
            scan.emit_coset_view(builder,D,coset,inverse=True)
        scan.emit_basis(builder,D,inverse=True)
        assert self.paid==self.eligible
        for flags in self.pending.values():
            builder.bit_store(flags,False)
            builder.free(flags)



class Schedule:
    def __init__(self, plan, original, km):
        self.plan = plan
        self.original = original
        self.km = km
        self.caches = {}
        self.first = {}
        self.support = {}
        self.last = {}
        self.next_point = 70
        self.peak = self.predictions = self.cached_cells = self.plain_cells = 0
        for ordinal, row in enumerate(plan['relations']):
            points = row['support_points']
            assert points == sorted(set(points)) and points[0] == row['first']
            assert points[-1] == row['last'] == row['target']
            self.first.setdefault(points[0], []).append(ordinal)
            for point in points:
                self.support.setdefault(point, []).append(ordinal)
            assert points[-1] not in self.last
            self.last[points[-1]] = ordinal
        assert set(self.support) == set(range(72, 4096))

    def point_cell(self, builder, d, k, mask, ladder):
        point = self.next_point
        assert 70 <= point < 4096
        self.next_point += 1
        for ordinal in self.first.get(point, ()):
            assert ordinal not in self.caches
            self.caches[ordinal] = builder.alloc_qubits(1)[0]
        self.peak = max(self.peak, len(self.caches))
        assert len(self.caches) <= self.plan['cache_budget']
        support = self.support.get(point, ())
        last = self.last.get(point)
        if support:
            assert all(ordinal in self.caches for ordinal in support)
            target = self.caches[last] if last is not None else None
            run = self.omission.enter_point(builder,point,mask)
            Gold.cell(builder, d, k, mask, ladder,
                      caches=[self.caches[ordinal] for ordinal in support], target_cache=target)
            self.omission.leave_point(builder,point,run,d,k,mask,ladder,[self.caches[o] for o in support],target)
            self.cached_cells += 1
            if target is not None:
                self.predictions += 1
                builder.free(self.km.array([self.caches.pop(last)]))
        else:
            assert last is None
            self.original(builder, d, k, mask, ladder)
            self.plain_cells += 1

    def finish(self):
        assert self.next_point == 4096 and not self.caches
        assert self.predictions == self.plan['relation_count']
        assert self.cached_cells == 4024 and self.plain_cells == 2
        assert self.peak == self.plan['measured_peak_live_caches']
        return dict(cache_budget=self.plan['cache_budget'], peak_live_caches=self.peak,
                    predictions=self.predictions, unconditional_pair_points=self.cached_cells-self.predictions, mask_guarded_prediction_points=self.predictions,
                    unchanged_points=self.plain_cells,
                    mean_saving_law='predictions - 5*E[zero masks on support] + 4*E[zero masks at predicted endpoints]',
                    all_caches_retired_zero_by_exact_identity=True)

@contextmanager
def install(pipeline, key, expected_source_sha256, *, expected_calls=1, cache_budget=None):
    """Wrap an invocation; the original provider body and checks execute intact."""
    assert _sha(__file__) == expected_source_sha256
    for name, pin in SOURCE_PINS.items():
        assert _sha(importlib.import_module(name).__file__) == pin, name
    provider = pipeline.Adaptive
    scan = provider.OriginalScan
    original_emit = provider.emit_scan
    original_point = scan.point_cell
    assert original_emit.__func__.__module__ == 'three_pivot_mode'
    assert original_point.__module__ == 'zero_mask_scan'
    assert scan.Base.point_cell.__module__ == 'scan10'
    assert not hasattr(provider, '_gold_scan_running')
    assert tuple(scan.fft_geometry()['cosets']) == tuple(range(0,4096,32))
    assert provider.geometry()['fixed_points'] == frozenset(range(1,70))
    certificate = _certificate()
    assert certificate['status'] == 'PASS_GLOBAL_ZERO_MOMENT_GOLD_PLAN'
    assert tuple(certificate['coordinate_rows']) == Gold.ROWS
    assert certificate['pair_sum_linear_remainder'] == Gold.LAMBDA
    had_emit = 'emit_scan' in vars(provider)
    old_attribute = vars(provider).get('emit_scan')
    ledger = dict(notice=NOTICE, status='RUNNING_P4O_MULTIPLE_RECOVERY_SCOPE', calls=[],
                  plan_sha256=ORIGINAL_PLAN_SHA256,
                  embedded_relations_checked=len(_RELATIONS),
                  moments_per_relation=106, basis_word_checks=4096,
                  provider_body_replaced=False, all_provider_checks_retained=True)
    running = False

    def emit(builder, *args, **kwargs):
        nonlocal running
        assert not running and scan.point_cell is original_point
        available = builder.num_free_qubits - 10
        budget = min(15, available) if cache_budget is None else cache_budget
        assert budget in (13,14,15) and budget <= available
        plan = next(p for p in certificate['plans'] if p['cache_budget'] == budget)
        schedule = Schedule(plan, original_point, km)
        schedule.omission = SkippedGold(builder,schedule)
        running = True
        scan.point_cell = schedule.point_cell
        try:
            result = original_emit(builder, *args, **kwargs)
            schedule.omission.pay(builder,scan,args[0] if args else kwargs["D"])
            measured = schedule.finish()
            extra = 11 * schedule.omission.recovery_count
            measured.update(eligible_omissions=schedule.omission.eligible,possible_recovery_ends=schedule.omission.recovery_count,phase_sweep_points=schedule.omission.paid,additional_static_T=extra,incremental_executed_gain_vs_P4M="4 per accepted omission recovered at a nonzero endpoint")
            assert result['point_tests'] == 4026 and result['static_T'] == 44286
            assert result['quantum_helpers'] == 10 and result['additional_adaptive_qubits'] == 0
            result = dict(result)
            result.update(static_T=44286-measured['predictions']+extra, quantum_helpers=10+budget,
                          actual_T_law='inherited_scan_T - predictions + 5*zero_masks_on_support - 4*zero_masks_on_predicted_endpoints - 4*accepted_omissions_recovered_at_nonzero_ends',
                          gold_cache=measured)
            ledger['calls'].append(measured)
            return result
        finally:
            scan.point_cell = original_point
            running = False

    provider.emit_scan = emit
    try:
        yield ledger
        assert not running and scan.point_cell is original_point
        assert len(ledger['calls']) == expected_calls
        ledger['status'] = 'PASS_P4O_EXACT_BUCKET_RECOVERY_AND_SCAN_OWNERS_RESTORED'
    finally:
        scan.point_cell = original_point
        if had_emit:
            provider.emit_scan = old_attribute
        else:
            del provider.emit_scan
        assert provider.emit_scan == original_emit
