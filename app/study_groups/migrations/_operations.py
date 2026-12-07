from django.db.migrations import AddField


class AddSharedField(AddField):
    """Keep a field introduced independently by both migration branches."""

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        if self.name not in from_state.models[app_label, self.model_name_lower].fields:
            super().database_forwards(app_label, schema_editor, from_state, to_state)

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        if self.name not in to_state.models[app_label, self.model_name_lower].fields:
            super().database_backwards(app_label, schema_editor, from_state, to_state)
