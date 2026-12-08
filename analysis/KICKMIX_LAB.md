# kickmix lab

- generated: `2026-12-08T05:09:18.799831+00:00`

## Shipped files

- `LICENSE.txt` (11358 B)

## Probe circuits

| probe | qubits | bits | num_toffoli_like | fields | error |
| :--- | ---: | ---: | ---: | :--- | :--- |
| `ccx` | 3 | 0 |  | {} |  |
| `cx` | 2 | 0 | 0 | {"C": "X"} |  |
| `cswap` | 3 | 0 |  | {} |  |
| `conditioned_ccx` | 3 | 1 |  | {} |  |
| `method_hmr_1args` |  |  |  |  | TypeError: hmr(): incompatible function arguments. The following argument types are supported:
    1. (self: kickmix.Cir |
| `method_hmr_2args` | 1 | 1 |  | {} |  |
| `method_hmr_3args` |  |  |  |  | TypeError: hmr(): incompatible function arguments. The following argument types are supported:
    1. (self: kickmix.Cir |
| `method_measure` |  |  |  |  | absent |
| `method_measure_and_reset` |  |  |  |  | absent |
| `method_reset_1args` | 1 | 0 |  | {} |  |
| `method_reset_2args` |  |  |  |  | TypeError: reset(): incompatible function arguments. The following argument types are supported:
    1. (self: kickmix.C |
| `method_reset_3args` |  |  |  |  | TypeError: reset(): incompatible function arguments. The following argument types are supported:
    1. (self: kickmix.C |
| `method_r` |  |  |  |  | absent |
| `method_init_zero` |  |  |  |  | absent |
| `method_bit_store_1args` |  |  |  |  | TypeError: bit_store(): incompatible function arguments. The following argument types are supported:
    1. (self: kickm |
| `method_bit_store_2args` |  |  |  |  | RuntimeError: Unable to cast Python instance of type <class 'kickmix.b'> to C++ type 'bool' |
| `method_bit_store_3args` |  |  |  |  | TypeError: bit_store(): incompatible function arguments. The following argument types are supported:
    1. (self: kickm |
| `method_reset_qubit` |  |  |  |  | absent |
| `method_z_measure` |  |  |  |  | absent |
| `method_measure_into` |  |  |  |  | absent |
| `method_store` |  |  |  |  | absent |
| `method_measure_bit` |  |  |  |  | absent |
| `method_hmr_qubit` |  |  |  |  | absent |
| `method_clean` |  |  |  |  | absent |
| `method_uncompute_by_measurement` |  |  |  |  | absent |
| `method_read` |  |  |  |  | absent |
| `method_bind` |  |  |  |  | absent |

## CircuitBuilder

```
A builder class that helps create a kickmix circuit.

Examples:
    >>> import kickmix as km
    >>> builder = km.CircuitBuilder()

    >>> target = builder.create_quantum_register(7, "target")
    >>> shift = builder.create_quantum_register(2, "shift")
    >>> builder.left_rotate(target, shift)
    >>> print(builder.finish_circuit().text_diagram())
    q0: -target[0]-SWAP-------------SWAP-------------SWAP-----------
                   |                |                |
    q1: -target[1]-SWAP-------------|----------------|----SWAP------
                   |                |                |    |
    q2: -target[2]-|----SWAP--------SWAP-------------|----|---------
                   |    |           |                |    |
    q3: -target[3]-|----|----SWAP---|----SWAP--------|----SWAP------
                   |    |    |      |    |           |    |
    q4: -target[4]-|----|----|------|----|----SWAP---SWAP-|---------
                   |    |    |      |    |    |      |    |
    q5: -target[5]-|----|----SWAP---|----|----SWAP---|----|----SWAP-
                   |    |    |      |    |    |      |    |    |
    q6: -target[6]-|----SWAP-|------|----SWAP-|------|----|----SWAP-
                   |    |    |      |    |    |      |    |    |
    q7: -shift[0]--@----@----@----@-|----|----|----@-|----|----|----
                                  | |    |    |    | |    |    |
    q8: -shift[1]-----------------X-@----@----@----X-@----@----@----

```
- `alloc_bits` `None` — alloc_bits(self: kickmix.CircuitBuilder, count: int) -> kickmix.array  Allocates classical bits to use as workspace in a circuit.  Allocated bits can be dealloc
- `alloc_qubits` `None` — alloc_qubits(self: kickmix.CircuitBuilder, count: int) -> kickmix.array  Allocates clean qubits to use as workspace in a circuit.  Allocated qubits can be deall
- `bit_store` `None` — bit_store(self: kickmix.CircuitBuilder, target: object, value: object, *, control: object = True) -> None  @signature def bit_store(self, target: km.b | km.arra
- `ccx` `None` — ccx(self: kickmix.CircuitBuilder, control1: object, control2: object, target: object) -> None               @signature def ccx(self, control1: bool | km.b | km.
- `ccz` `None` — ccz(self: kickmix.CircuitBuilder, control1: object, control2: object, control3: object) -> None  @signature def ccz(self, control1: bool | km.b | km.q | km.arra
- `create_classical_register` `None` — create_classical_register(self: kickmix.CircuitBuilder, length: int, name: str) -> kickmix.array  Creates a classical register.  Reserves the given number of bi
- `create_quantum_register` `None` — create_quantum_register(self: kickmix.CircuitBuilder, length: int, name: str) -> kickmix.array  Creates a quantum register.  Reserves the given number of qubits
- `cswap` `None` — cswap(self: kickmix.CircuitBuilder, control: object, target1: object, target2: object) -> None  @signature def cswap(self, control: bool | km.b | km.q | km.arra
- `cx` `None` — cx(self: kickmix.CircuitBuilder, control: object, target: object) -> None  @signature def cx(self, control: bool | km.b | km.q | km.array, target: km.q | km.b |
- `cz` `None` — cz(self: kickmix.CircuitBuilder, control1: object, control2: object) -> None  @signature def cz(self, control1: bool | km.b | km.q | km.array, control2: bool | 
- `debug_print` `None` — debug_print(self: kickmix.CircuitBuilder, arg: object) -> None  @signature def debug_print(self, arg: km.q | km.b | bool | km.xb | km.xbool | km.array | Sequenc
- `del_and` `None` — del_and(self: kickmix.CircuitBuilder, control1: object, control2: object, target: object) -> None  @signature def del_and(self, control1: bool | km.b | km.q | k
- `del_gf2_div` `None` — del_gf2_div(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object, field: object = None) -> None  @signature def del_gf2_div(self, lhs: km.a
- `del_gf2_div_with_scaffold` `None` — del_gf2_div_with_scaffold(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object, scaffold: object, field: object = None) -> None  @signature
- `del_gf2_inverse` `None` — del_gf2_inverse(self: kickmix.CircuitBuilder, input: object, *, target: object, field: object = None) -> None  @signature def del_gf2_inverse(self, input: km.ar
- `del_gf2_inverse_with_scaffold` `None` — del_gf2_inverse_with_scaffold(self: kickmix.CircuitBuilder, input: object, *, target: object, scaffold: object, field: object = None) -> None  @signature def de
- `del_gf2_mul` `None` — del_gf2_mul(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object, field: object = None, control: object = True) -> None  @signature def del
- `del_lookup` `None` — del_lookup(self: kickmix.CircuitBuilder, *, table: object, address: object, target: object) -> None  @signature def del_lookup(self, *, table: Iterable[int], ad
- `finish_circuit` `None` — finish_circuit(self: kickmix.CircuitBuilder) -> kickmix.Circuit  Returns the circuit built by the circuit builder.  Examples:     >>> import kickmix as km     >
- `flip_if_equal` `None` — flip_if_equal(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object, control: object = True) -> None  @signature def flip_if_equal(self, lhs
- `flip_if_greater_than` `None` — flip_if_greater_than(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object, or_equal: object = False, control: object = True, btol: float = 
- `flip_if_less_than` `None` — flip_if_less_than(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object, or_equal: object = False, control: object = True, btol: float = inf
- `free` `None` — free(self: kickmix.CircuitBuilder, arg: object) -> None  @signature def free(self, arg: km.q | km.b | km.array | Sequence[km.q | km.b]) -> None: Frees allocated
- `gf2_iadd` `None` — gf2_iadd(self: kickmix.CircuitBuilder, offset: object, *, target: object, field: object = None, control: object = True) -> None  @signature def gf2_iadd(self, o
- `gf2_idiv` `None` — gf2_idiv(self: kickmix.CircuitBuilder, divisor: object, *, target: object, field: object = None) -> None  @signature def gf2_idiv(self, divisor: int, *, target:
- `gf2_imul` `None` — gf2_imul(self: kickmix.CircuitBuilder, factor: object, *, target: object, field: object = None) -> None  @signature def gf2_imul(self, factor: int, *, target: k
- `gf2_phase_by_product` `None` — gf2_phase_by_product(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, mask: object, field: object = None) -> None  @signature def gf2_phase_by_product
- `hmr` `None` — hmr(self: kickmix.CircuitBuilder, target: object, output: object) -> None  @signature def hmr(self, target: km.q | km.array | Sequence[km.q], output: km.b | km.
- `iadd` `None` — iadd(self: kickmix.CircuitBuilder, offset: object, *, target: object, control: object = True, btol: float = inf) -> None  @signature def iadd(self, offset: km.a
- `info_tag` `None` — info_tag(self: kickmix.CircuitBuilder, text: str) -> None  @signature def info_tag(self, text: str) -> None: Appends an INFO_TAG instruction into the circuit.  
- `init_and` `None` — init_and(self: kickmix.CircuitBuilder, control1: object, control2: object, target: object) -> None  @signature def init_and(self, control1: bool | km.b | km.q |
- `init_gf2_div` `None` — init_gf2_div(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object = 'alloc', field: object = None) -> object  @signature def init_gf2_div(s
- `init_gf2_div_with_scaffold` `None` — init_gf2_div_with_scaffold(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object = 'alloc', field: object = None) -> object  @signature def 
- `init_gf2_inverse` `None` — init_gf2_inverse(self: kickmix.CircuitBuilder, input: object, *, target: object = 'alloc', field: object = None) -> object  @signature def init_gf2_inverse(self
- `init_gf2_inverse_with_scaffold` `None` — init_gf2_inverse_with_scaffold(self: kickmix.CircuitBuilder, input: object, *, target: object = 'alloc', field: object = None) -> object  @signature def init_gf
- `init_gf2_mul` `None` — init_gf2_mul(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object = 'alloc', field: object = None, control: object = True) -> object  @sign
- `init_lookup` `None` — init_lookup(self: kickmix.CircuitBuilder, *, table: object, address: object, target: object) -> None  @signature def init_lookup(self, *, table: Iterable[int], 
- `isub` `None` — isub(self: kickmix.CircuitBuilder, offset: object, *, target: object, control: object = True, btol: float = inf) -> None  @signature def isub(self, offset: km.a
- `ixor_gf2_div` `None` — ixor_gf2_div(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object, field: object = None) -> None  @signature def ixor_gf2_div(self, lhs: km
- `ixor_gf2_mul` `None` — ixor_gf2_mul(self: kickmix.CircuitBuilder, lhs: object, rhs: object, *, target: object, field: object = None, control: object = True) -> None  @signature def ix
- `left_rotate` `None` — left_rotate(self: kickmix.CircuitBuilder, target: object, shift: object = 1, *, control: object = True) -> None               @signature def left_rotate(self, t
- `mark` `None` — mark(self: kickmix.CircuitBuilder, name: str) -> kickmix._CircuitBuilderMark  @signature def mark(self, name: str) -> Any: Returns a context manager that emits 
- `max_qubits` `None` — @signature def max_qubits(self) -> int | float: Returns the maximum number of qubits allowed when building circuits.  Examples:     >>> import kickmix as km    
- `multi_controlled_x` `None` — multi_controlled_x(self: kickmix.CircuitBuilder, controls: object, target: object) -> None  @signature def multi_controlled_x(self, controls: km.array | Sequenc
- `neg` `None` — neg(self: kickmix.CircuitBuilder) -> None  Appends a NEG instruction that flips the global phase by -1.  Inside a classical condition block (see `push_condition
- `neg_if` `None` — neg_if(self: kickmix.CircuitBuilder, condition: object) -> None  @signature def neg_if(self, condition: km.b) -> None: Appends a classically-conditioned NEG ins
- `num_allocated_qubits` `None` — Returns the current number of allocated qubits. 
- `num_free_qubits` `None` — @signature def num_free_qubits(self) -> int | float: Returns how many more qubits can be allocated before hitting max_qubits.  Examples:     >>> import kickmix 
- `pop_condition` `None` — pop_condition(self: kickmix.CircuitBuilder) -> None  Appends a POP_CONDITION instruction to pop from the condition stack.  Should be paired with a preceding cal
- `push_condition` `None` — push_condition(self: kickmix.CircuitBuilder, condition: object) -> None  @signature def push_condition(self, condition: km.b) -> None: Appends a PUSH_CONDITION 
- `reset` `None` — reset(self: kickmix.CircuitBuilder, target: object) -> None  @signature def reset(self, target: km.q | km.array | Sequence[km.q]) -> None: Appends Z-basis reset
- `right_rotate` `None` — right_rotate(self: kickmix.CircuitBuilder, target: object, shift: object = 1, *, control: object = True) -> None               @signature def right_rotate(self,
- `set_max_qubits` `None` — set_max_qubits(self: kickmix.CircuitBuilder, limit: object) -> None  @signature def set_max_qubits(self, limit: int | float) -> None:  Sets the maximum number o
- `swap` `None` — swap(self: kickmix.CircuitBuilder, target1: object, target2: object) -> None  @signature def swap(self, target1: km.q | km.b | km.xb | km.array, target2: km.q |
- `unary_iteration` `None` — unary_iteration(self: kickmix.CircuitBuilder, address: object, address_values: object = None, *, control: object = True) -> kickmix.UnaryIterationCursor  @signa
- `x` `None` — x(self: kickmix.CircuitBuilder, target: object) -> None  @signature def x(self, target: km.q | km.b | km.xb | km.xbool | Literal['|+>', '|->'] | km.array | Sequ
- `z` `None` — z(self: kickmix.CircuitBuilder, target: object) -> None  @signature def z(self, target: km.q | km.b | bool | km.array | Sequence[km.q | km.b | bool]) -> None: A
- `z_pow` `None` — z_pow(self: kickmix.CircuitBuilder, target: object, exponent: object) -> None               @signature def z_pow(self, target: km.q | km.array | Sequence[km.q],

## Circuit

```
An immutable kickmix circuit.

Examples:
    >>> import kickmix as km
    >>> circuit = km.Circuit('''
    ...     X q0
    ...     CX q0 q9
    ... ''')

    >>> simulator = km.Simulator(batch_size=1)
    >>> print(simulator.read_within_shot(km.q(9), shot_index=0))
    False
    >>> simulator.do(circuit)
    >>> print(simulator.read_within_shot(km.q(9), shot_index=0))
    True

```
- `flame_chart_svg` `None` — flame_chart_svg(self: kickmix.Circuit) -> str  @signature def flame_chart_svg(self) -> str: Returns a flame chart of qubits and operations in the circuit.  In o
- `from_file` `None` — from_file(path: object, format: str = 'auto') -> kickmix.Circuit  @signature def from_file(path: str | pathlib.Path | io.IOBase, format: Literal['auto', 'kmx', 
- `html_diagram` `None` — html_diagram(self: kickmix.Circuit) -> str  @signature def html_diagram(self) -> str: Returns an html diagram of the circuit.  Examples:     >>> import kickmix 
- `num_bits` `None` — Returns the number of bits used by the circuit.
- `num_qubits` `None` — Returns the number of qubits used by the circuit.
- `num_registers` `None` — Returns the number of registers used by the circuit.
- `operation_statistics` `None` — operation_statistics(self: kickmix.Circuit) -> kickmix.OperationStatistics  @signature def operation_statistics(self) -> km.OperationStatistics: Counts how many
- `reaction_depth` `None` — reaction_depth(self: kickmix.Circuit) -> int  @signature def reaction_depth(self) -> int: Returns the reaction depth of the circuit, assuming it is powered by C
- `register_data` `None` — @signature def register_data(self) -> dict[str | km.r, km.array]: The names and contents of registers in the circuit, as a dict.  Examples:     >>> import kickm
- `text_diagram` `None` — text_diagram(self: kickmix.Circuit) -> str  @signature def text_diagram(self) -> str: Returns a text diagram of the circuit.  Examples:     >>> import kickmix a
- `to_file` `None` — to_file(self: kickmix.Circuit, path: object, format: str = 'kmx') -> None  @signature def to_file(self, path: str | pathlib.Path | io.IOBase, format: Literal['k

## Simulator

```
An interactive kickmix simulator.

```
- `batch_size` `None` — The number of shots being tracked by the simulator. 
- `clear_for_shot` `None` — clear_for_shot(self: kickmix.Simulator) -> None  Zeroes all data that should be reset between shots from a circuit.  When using the simulator to repeatedly samp
- `clear_operation_statistics` `None` — clear_operation_statistics(self: kickmix.Simulator) -> None  Zeroes all accumulated operation statistics on the simulator.  Examples:     >>> import kickmix as 
- `counting_operations` `None` — Whether operation execution statistics are recorded during `do(...)`.  Note that recording operation counts incurs per-instruction counter overhead (~2-4x on fa
- `debug_print` `None` — @signature def debug_print(self) -> bool | Callable[[km.q | km.b | None, np.ndarray, km.b | None, np.ndarray], None]: Controls how `DEBUG_PRINT` instructions ar
- `do` `None` — do(self: kickmix.Simulator, circuit: kickmix.Circuit) -> None  @signature def do(self, circuit: km.Circuit) -> None: Applies the instructions from the circuit t
- `operation_statistics` `None` — operation_statistics(self: kickmix.Simulator, shot_index: Optional[int] = None) -> kickmix.OperationStatistics  @signature def operation_statistics(self, shot_i
- `read_across_shots` `None` — read_across_shots(self: kickmix.Simulator, indices: object, *, out: object = None) -> object  @signature def read_across_shots(self, indices: km.q | km.b | bool
- `read_phase_flipped_across_shots` `None` — read_phase_flipped_across_shots(self: kickmix.Simulator, *, out: object = None) -> object  @signature def read_phase_flipped_across_shots(self, *, out: Any = No
- `read_shot_phase` `None` — read_shot_phase(self: kickmix.Simulator, shot_index: int) -> object  @signature def read_shot_phase(self, shot_index: int) -> int | fractions.Fraction: Returns 
- `read_within_shot` `None` — read_within_shot(self: kickmix.Simulator, indices: object, shot_index: object, *, out: object = None) -> object  @signature def read_within_shot(self, indices: 
- `use_same_registers_as` `None` — use_same_registers_as(self: kickmix.Simulator, circuit: kickmix.Circuit) -> None  @signature def use_same_registers_as(self, circuit: km.Circuit) -> None: Copie
- `write_across_shots` `None` — write_across_shots(self: kickmix.Simulator, index: object, new_value: object) -> None  @signature def write_across_shots(self, index: km.q | km.b | str | km.r |
- `write_shot_phase` `None` — write_shot_phase(self: kickmix.Simulator, shot_index: int, new_phase_half_turns: object) -> None  @signature def write_shot_phase(self, shot_index: int, new_pha
- `write_within_shot` `None` — write_within_shot(self: kickmix.Simulator, index: object, shot_index: object, new_value: object) -> None  @signature def write_within_shot(self, index: km.q | k

## OperationStatistics

```
Operation count statistics from a `km.Circuit` or `km.Simulator`.

Acts as a read-only mapping from base operation name (`'X'`,
`'CX'`, `'CCX'`, `'Z_POW'`, etc.) to count, so `stats['X']`,
`stats.get('X')`, `'X' in stats`, `dict(stats)`, `stats.keys()`,
`stats.values()`, and `stats.items()` all work directly. Also
provides resource helpers (`num_instructions`, `num_toffoli_like`,
`num_t_like`, `num_z_pow`, and `z_pow_clifford_hierarchy_counts`).

Examples:
    >>> import kickmix as km
    >>> c = km.Circuit('''
    ...     X q0
    ...     CCX q0 q1 q2
    ...     Z_POW q0 0.25
    ... ''')
    >>> stats = c.operation_statistics()
    >>> stats.num_toffoli_like, stats.num_t_like, stats['X']
    (1, 1, 1)
    >>> dict(stats)['CCX']
    1

```
- `get` `None` — get(self: kickmix.OperationStatistics, key: str, default: object = None) -> object  @signature def get(self, key: str | Literal['NEG', 'BIT_INVERT', 'BIT_STORE0
- `items` `None` — items(self: kickmix.OperationStatistics) -> list  @signature def items(self) -> list[tuple[str, int]]: Returns `(op_name, count)` pairs for all non-zero operati
- `keys` `None` — keys(self: kickmix.OperationStatistics) -> list  @signature def keys(self) -> list[str]: Returns base operation names that have non-zero counts.  Examples:     
- `num_instructions` `None` — The total number of operations across all operation types.  Examples:     >>> import kickmix as km     >>> c = km.Circuit('''     ...     X q0     ...     CX q0
- `num_non_clifford` `None` — The number of non-Clifford operations that were counted.  This count includes CCX gates, CCZ gates, CSWAP gates, and Z_POW gates with an exponent that isn't a m
- `num_t_like` `None` — The number of T-like `Z_POW` operations (Clifford hierarchy level 3).  T-like gates are `Z_POW` operations whose angle is an odd multiple of `0.25` half turns (
- `num_toffoli_like` `None` — The number of Toffoli-like (`CCX`, `CCZ`, and `CSWAP`) operations.  Includes both unconditional (`CCX q0 q1 q2`, `CCZ q0 q1 q2`, `CSWAP q0 q1 q2`) and classical
- `num_z_pow` `None` — num_z_pow(self: kickmix.OperationStatistics, min_clifford_hierarchy_level: int = 0, max_clifford_hierarchy_level: Optional[int] = None) -> int  @signature def n
- `values` `None` — values(self: kickmix.OperationStatistics) -> list  @signature def values(self) -> list[int]: Returns non-zero counts corresponding to `stats.keys()`.  Examples:
- `z_pow_clifford_hierarchy_counts` `None` — @signature def z_pow_clifford_hierarchy_counts(self) -> dict[int, int]: Maps each present `Z_POW` Clifford hierarchy level to its count.  Only levels `k` (`0 <=


## HMR / measurement semantics


