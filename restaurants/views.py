from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import MenuItem, Restaurant, Category


# ───────────────── MENU LIST (CUSTOMER SIDE) ─────────────────
def menu_list(request):

    query = request.GET.get('q')
    sort = request.GET.get('sort')
    category_id = request.GET.get('category')

    items = MenuItem.objects.filter(available=True).select_related('category','restaurant')
    categories = Category.objects.all()

    # search
    if query:
        items = items.filter(name__icontains=query) | items.filter(description__icontains=query)

    # filter category
    if category_id:
        items = items.filter(category__id=category_id)

    # price sorting
    if sort == "low":
        items = items.order_by("price")

    elif sort == "high":
        items = items.order_by("-price")

    return render(request,"menu.html",{
        "items":items,
        "query":query,
        "sort":sort,
        "categories":categories,
        "selected_category":category_id
    })


# ───────────────── OWNER DASHBOARD ─────────────────
@login_required
def owner_dashboard(request):

    try:
        profile = request.user.userprofile
        if profile.role != "OWNER":
            messages.error(request,"Owner access required")
            return redirect("home")
    except:
        return redirect("home")

    from orders.models import Order

    restaurants = Restaurant.objects.filter(owner=request.user)

    orders = Order.objects.filter(
        restaurant__owner=request.user
    ).order_by("-created_at")

    menu_items = MenuItem.objects.filter(
        restaurant__owner=request.user
    ).select_related("category","restaurant")

    return render(request,"owner_dashboard.html",{
        "restaurants":restaurants,
        "orders":orders,
        "menu_items":menu_items
    })


# ───────────────── OWNER CREATE RESTAURANT ─────────────────
@login_required
def add_restaurant(request):

    try:
        profile = request.user.userprofile
        if profile.role != "OWNER":
            return redirect("home")
    except:
        return redirect("home")

    if request.method == "POST":

        name = request.POST.get("name")
        phone = request.POST.get("phone")
        address = request.POST.get("address")

        if not name:
            messages.error(request,"Restaurant name required")
            return redirect("add_restaurant")

        Restaurant.objects.create(
            name=name,
            phone=phone,
            address=address,
            owner=request.user
        )

        messages.success(request,"Restaurant created successfully")

        return redirect("owner_dashboard")

    return render(request,"add_restaurant.html")


# ───────────────── OWNER ADD MENU ITEM ─────────────────
@login_required
def add_menu_item(request):

    try:
        profile = request.user.userprofile
        if profile.role != "OWNER":
            return redirect("home")
    except:
        return redirect("home")

    restaurants = Restaurant.objects.filter(owner=request.user)

    categories = Category.objects.filter(
        restaurant__owner=request.user
    ).distinct()

    if request.method == "POST":

        name = request.POST.get("name")
        description = request.POST.get("description")
        price = request.POST.get("price")

        restaurant_id = request.POST.get("restaurant")
        category_id = request.POST.get("category")

        if not name or not price:
            messages.error(request,"Food name and price required")
            return redirect("add_menu_item")

        try:

            restaurant = Restaurant.objects.get(
                id=restaurant_id,
                owner=request.user
            )

            category = Category.objects.get(id=category_id)

            MenuItem.objects.create(
                name=name,
                description=description,
                price=float(price),
                restaurant=restaurant,
                category=category,
                available=True
            )

            messages.success(request,"Menu item added successfully")

            return redirect("owner_dashboard")

        except Exception:
            messages.error(request,"Invalid restaurant or category")

    return render(request,"add_menu_item.html",{
        "restaurants":restaurants,
        "categories":categories
    })


# ───────────────── TOGGLE FOOD AVAILABILITY ─────────────────
@login_required
def toggle_item_availability(request,item_id):

    item = get_object_or_404(
        MenuItem,
        id=item_id,
        restaurant__owner=request.user
    )

    item.available = not item.available
    item.save()

    if item.available:
        messages.success(request,f"{item.name} is now available")
    else:
        messages.success(request,f"{item.name} is now unavailable")

    return redirect("owner_dashboard")


# ───────────────── OWNER UPDATE ORDER STATUS ─────────────────
@login_required
def update_order_status(request,order_id):

    from orders.models import Order

    order = get_object_or_404(
        Order,
        id=order_id,
        restaurant__owner=request.user
    )

    if request.method == "POST":

        new_status = request.POST.get("status")

        valid_status = ["PENDING","CONFIRMED","DELIVERED"]

        if new_status in valid_status:

            order.status = new_status
            order.save()

            messages.success(
                request,
                f"Order #{order.id} updated to {new_status}"
            )

    return redirect("owner_dashboard")

@login_required
def add_category(request):

    try:
        profile = request.user.userprofile
        if profile.role != 'OWNER':
            return redirect('home')
    except:
        return redirect('home')

    restaurants = Restaurant.objects.filter(owner=request.user)

    if request.method == "POST":

        name = request.POST.get("name")
        restaurant_id = request.POST.get("restaurant")

        if not name or not restaurant_id:
            messages.error(request, "All fields are required.")
            return redirect("add_category")

        restaurant = get_object_or_404(Restaurant, id=restaurant_id, owner=request.user)

        Category.objects.create(
            name=name,
            restaurant=restaurant
        )

        messages.success(request, "Category created successfully.")
        return redirect("owner_dashboard")

    return render(request, "add_category.html", {
        "restaurants": restaurants
    })
