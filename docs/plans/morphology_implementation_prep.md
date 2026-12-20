## Hook consolidation

### Dependency resolution

`check_dependents` in `norm_step.py` takes a `NormStep` struct and `ProjectState`.
A generic funct needs:
- curr_struct
- id_field
- foreign_type
- foreign_field
- check type: match or containment

### Field popping/appending

- `norm_spec.py` uses dedicated functions
- likewise `mapping_norm.py`
