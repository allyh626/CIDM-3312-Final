from django import forms
from django.utils import timezone

from .models import SavedCat

NOTE_MAX_LENGTH = 5000


class NoteForm(forms.ModelForm):
    """The one note on a saved cat. Blank is allowed and stored as an empty string."""

    note = forms.CharField(
        label="Your note",
        required=False,
        max_length=NOTE_MAX_LENGTH,
        widget=forms.Textarea(attrs={"rows": 5}),
    )

    class Meta:
        model = SavedCat
        fields = ["note"]

    def save(self, commit=True):
        # The edited time records a change to the note's text, not every submit.
        if "note" in self.changed_data:
            self.instance.note_edited = timezone.now()
        return super().save(commit)
