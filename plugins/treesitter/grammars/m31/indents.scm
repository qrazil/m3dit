[
  (block)
  (field_declaration_list)
  (method_signature_list)
  (enum_variant_list)
  (match_block)
  (parameter_list)
  (argument_list)
  (list_literal)
  (repeat_literal)
  (map_literal)
] @indent.begin

(block
  "}" @indent.end)

(field_declaration_list
  "}" @indent.end)

(method_signature_list
  "}" @indent.end)

(enum_variant_list
  "}" @indent.end)

(match_block
  "}" @indent.end)

[
  ")"
  "]"
  "}"
] @indent.branch

(string_literal) @indent.ignore

(comment) @indent.auto
