; Highlights for m31 (tests/data/m31/grammar.js). A later pattern wins over an earlier one.
; The grammar does not know which names are types or modules; for names in value position the
; spelling decides, as the house style writes them: Type, PREFIX_module, CONSTANT, anything_else.

; names
(identifier) @variable

((identifier) @type
  (#lua-match? @type "^[A-Z]"))

((identifier) @module
  (#lua-match? @module "^[A-Z][A-Z0-9]*_[a-z]"))

((identifier) @constant
  (#lua-match? @constant "^[A-Z][A-Z0-9_]*$"))

(field_identifier) @variable.member

((field_identifier) @constant
  (#lua-match? @constant "^[A-Z]"))

(type_identifier) @type

(primitive_type) @type.builtin

((type_identifier) @type.builtin
  (#any-of? @type.builtin "Arena" "Array" "Chan" "FlatList" "List" "Map" "Option" "OrderedMap" "Result"))

(scoped_type_identifier
  module: (identifier) @module)

(module_path
  (identifier) @module)

(this) @variable.builtin

(discard) @character.special

; declarations
(function_declaration
  name: (identifier) @function)

(function_declaration
  receiver: (receiver)
  name: (identifier) @function.method)

(primitive_declaration
  name: (identifier) @function)

(method_signature
  name: (identifier) @function.method)

(parameter
  name: (identifier) @variable.parameter)

(native_parameter
  name: (identifier) @variable.parameter)

(field_declaration
  name: (identifier) @variable.member)

(enum_variant
  name: (identifier) @constant)

(match_arm
  variant: (identifier) @constant)

; calls
(call_expression
  function: (identifier) @function.call)

(call_expression
  function: (field_expression
    field: (field_identifier) @function.method.call))

((call_expression
  function: (identifier) @constructor)
  (#lua-match? @constructor "^[A-Z]"))

((call_expression
  function: (field_expression
    field: (field_identifier) @constructor))
  (#lua-match? @constructor "^[A-Z]"))

((call_expression
  function: (identifier) @function.builtin)
  (#any-of? @function.builtin "clone" "close" "concat" "print" "recv" "send" "stack" "trap"))

(named_argument
  name: (identifier) @variable.parameter)

; literals
(integer_literal) @number

(float_literal) @number.float

[
  (true)
  (false)
] @boolean

(string_literal) @string

(character_literal) @character

(escape_sequence) @string.escape

; keywords
"import" @keyword.import

[
  "type"
  "interface"
  "enum"
  "distinct"
] @keyword.type

[
  "const"
  "static"
  "prim"
  "nonblocking"
  (visibility_modifier)
] @keyword.modifier

(native_parameter
  [
    "in"
    "out"
    "inout"
    "range"
  ] @keyword.modifier)

[
  "if"
  "else"
  "match"
  "case"
] @keyword.conditional

[
  "for"
  "while"
  "break"
  "continue"
] @keyword.repeat

(for_statement
  "in" @keyword.repeat)

"return" @keyword.return

"spawn" @keyword.coroutine

; operators and punctuation
[
  "="
  "=>"
  "+"
  "-"
  "*"
  "/"
  "%"
  "=="
  "!="
  "<"
  "<="
  ">"
  ">="
  "&&"
  "||"
  "!"
  "&"
  "|"
  "^"
  "~"
  "<<"
  ">>"
  ".."
  "?"
] @operator

[
  "("
  ")"
  "["
  "]"
  "{"
  "}"
] @punctuation.bracket

(type_arguments
  [
    "<"
    ">"
  ] @punctuation.bracket)

(type_parameters
  [
    "<"
    ">"
  ] @punctuation.bracket)

[
  ";"
  ","
  "."
  ":"
] @punctuation.delimiter

; comments
(comment) @comment @spell

((comment) @comment.documentation
  (#lua-match? @comment.documentation "^///[^/]"))

((comment) @comment.documentation
  (#lua-match? @comment.documentation "^///$"))

((comment) @comment.documentation
  (#lua-match? @comment.documentation "^/[*][*][^*/]"))
