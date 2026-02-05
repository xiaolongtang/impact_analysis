from neomodel import (
    StructuredNode,
    StringProperty,
    BooleanProperty,
    RelationshipTo,
)


class DataModel(StructuredNode):
    model_id = StringProperty(unique_index=True, required=True)
    field_name = StringProperty(index=True, required=True)
    name = StringProperty(required=True)

    transforms_to = RelationshipTo("DataModel", "TRANSFORMS_TO")
    has_source = RelationshipTo("Transformation", "HAS_SOURCE")


class Transformation(StructuredNode):
    transformation_id = StringProperty(unique_index=True, required=True)
    directive = BooleanProperty(required=True)
    source_model_id = StringProperty(required=True)
    target_model_id = StringProperty(required=True)

    has_target = RelationshipTo("DataModel", "HAS_TARGET")
