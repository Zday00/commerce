from django import forms


class ListingForm(forms.Form):
    title = forms.CharField(max_length=200)
    description = forms.CharField(widget=forms.Textarea)
    starting_bid = forms.DecimalField(min_value=0.01)
    image_url = forms.URLField(required=False, label="Image URL (optional)")
    category = forms.CharField(max_length=100, required=False, label="Category (optional)")


class BidForm(forms.Form):
    amount = forms.DecimalField(min_value=0.01, label="Your bid")


class CommentForm(forms.Form):
    content = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), label="Add a comment")