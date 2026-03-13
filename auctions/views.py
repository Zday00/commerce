from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import HttpResponseRedirect
from django.shortcuts import render, get_object_or_404
from django.urls import reverse

from .models import User, AuctionListing, Bid, Comment
from .forms import ListingForm, BidForm, CommentForm


def index(request):
    listings = AuctionListing.objects.filter(is_active=True)
    return render(request, "auctions/index.html", {"listings": listings})


@login_required
def create_listing(request):
    if request.method == "POST":
        form = ListingForm(request.POST)
        if form.is_valid():
            listing = AuctionListing(
                title=form.cleaned_data["title"],
                description=form.cleaned_data["description"],
                starting_bid=form.cleaned_data["starting_bid"],
                image_url=form.cleaned_data["image_url"],
                category=form.cleaned_data["category"],
                created_by=request.user
            )
            listing.save()
            return HttpResponseRedirect(reverse("index"))
    else:
        form = ListingForm()
    return render(request, "auctions/create.html", {"form": form})


def listing_page(request, listing_id):
    listing = get_object_or_404(AuctionListing, pk=listing_id)
    on_watchlist = request.user.is_authenticated and listing.watchlist.filter(pk=request.user.pk).exists()
    bid_form = BidForm()
    comment_form = CommentForm()
    error = None

    if request.method == "POST":
        if "bid" in request.POST:
            bid_form = BidForm(request.POST)
            if bid_form.is_valid():
                amount = bid_form.cleaned_data["amount"]
                if amount < listing.starting_bid or amount <= listing.current_price():
                    error = "Bid must be at least the starting bid and higher than the current price."
                else:
                    Bid.objects.create(listing=listing, bidder=request.user, amount=amount)
                    return HttpResponseRedirect(reverse("listing", args=[listing_id]))

        elif "comment" in request.POST:
            comment_form = CommentForm(request.POST)
            if comment_form.is_valid():
                Comment.objects.create(
                    listing=listing,
                    author=request.user,
                    content=comment_form.cleaned_data["content"]
                )
                return HttpResponseRedirect(reverse("listing", args=[listing_id]))

        elif "close" in request.POST:
            top_bid = listing.bids.order_by("-amount").first()
            if top_bid:
                listing.winner = top_bid.bidder
            listing.is_active = False
            listing.save()
            return HttpResponseRedirect(reverse("listing", args=[listing_id]))

    return render(request, "auctions/listing.html", {
        "listing": listing,
        "on_watchlist": on_watchlist,
        "bid_form": bid_form,
        "comment_form": comment_form,
        "comments": listing.comments.all(),
        "error": error,
    })


@login_required
def toggle_watchlist(request, listing_id):
    listing = get_object_or_404(AuctionListing, pk=listing_id)
    if listing.watchlist.filter(pk=request.user.pk).exists():
        listing.watchlist.remove(request.user)
    else:
        listing.watchlist.add(request.user)
    return HttpResponseRedirect(reverse("listing", args=[listing_id]))


@login_required
def watchlist(request):
    listings = request.user.watchlist.all()
    return render(request, "auctions/watchlist.html", {"listings": listings})


def categories(request):
    cats = AuctionListing.objects.filter(is_active=True).exclude(category="").values_list("category", flat=True).distinct()
    return render(request, "auctions/categories.html", {"categories": cats})


def category_page(request, category):
    listings = AuctionListing.objects.filter(is_active=True, category=category)
    return render(request, "auctions/category.html", {"listings": listings, "category": category})


def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "auctions/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "auctions/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "auctions/register.html", {
                "message": "Passwords must match."
            })
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "auctions/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "auctions/register.html")