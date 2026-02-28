from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from myapp.models import Product, Category, Order, OrderItem
from myapp.cart import Cart
from myapp.forms import UserRegisterForm
from myapp.chatbot import get_chatbot_response


def home(request):
    featured_products = Product.objects.filter(stock__gt=0)[:6]
    categories = Category.objects.all()
    cart = Cart(request)
    return render(request, 'home.html', {
        'featured_products': featured_products,
        'categories': categories,
        'cart_items_count': len(cart)
    })


def product_list(request):
    category_id = request.GET.get('category')
    search_query = request.GET.get('search')
    
    products = Product.objects.filter(stock__gt=0)
    categories = Category.objects.all()
    
    if category_id:
        products = products.filter(category_id=category_id)
    
    if search_query:
        products = products.filter(name__icontains=search_query)
    
    cart = Cart(request)
    return render(request, 'product_list.html', {
        'products': products,
        'categories': categories,
        'cart_items_count': len(cart)
    })


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    related_products = Product.objects.filter(category=product.category).exclude(id=product.id)[:4]
    cart = Cart(request)
    return render(request, 'product_detail.html', {
        'product': product,
        'related_products': related_products,
        'cart_items_count': len(cart)
    })


def cart_view(request):
    cart = Cart(request)
    return render(request, 'cart.html', {
        'cart': cart,
        'cart_items_count': len(cart)
    })


def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))
    
    if product.stock >= quantity:
        cart.add(product_id, quantity)
        messages.success(request, f'Added {product.name} to cart')
    else:
        messages.error(request, 'Not enough stock available')
    
    return redirect('cart')


def cart_remove(request, product_id):
    cart = Cart(request)
    cart.remove(product_id)
    messages.success(request, 'Item removed from cart')
    return redirect('cart')


def cart_update(request, product_id):
    cart = Cart(request)
    quantity = int(request.POST.get('quantity', 1))
    
    product = get_object_or_404(Product, id=product_id)
    if quantity > 0 and quantity <= product.stock:
        cart.cart[str(product_id)]['quantity'] = quantity
        cart.save()
        messages.success(request, 'Cart updated')
    else:
        messages.error(request, 'Invalid quantity')
    
    return redirect('cart')


@login_required
def checkout(request):
    cart = Cart(request)
    
    if len(cart) == 0:
        messages.error(request, 'Your cart is empty')
        return redirect('cart')
    
    if request.method == 'POST':
        order = Order.objects.create(
            user=request.user,
            paid=True,
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'),
            email=request.POST.get('email'),
            phone=request.POST.get('phone'),
            address=request.POST.get('address'),
            city=request.POST.get('city'),
            postal_code=request.POST.get('postal_code'),
            country=request.POST.get('country'),
        )
        
        for item in cart:
            product = item['product']
            quantity = item['quantity']
            price = item['price']
            
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price=price
            )
            
            product.stock -= quantity
            product.save()
        
        cart.clear()
        messages.success(request, 'Order placed successfully!')
        return redirect('order_history')
    
    return render(request, 'checkout.html', {
        'cart': cart,
        'cart_items_count': len(cart)
    })


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'order_history.html', {
        'orders': orders,
        'cart_items_count': 0
    })


def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('home')
    else:
        form = UserRegisterForm()
    return render(request, 'register.html', {'form': form})


def chatbot_view(request):
    cart = Cart(request)
    return render(request, 'chatbot.html', {
        'cart_items_count': len(cart)
    })


@csrf_exempt
def chatbot_api(request):
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        user_message = data.get('message', '')
        
        if user_message.strip():
            response = get_chatbot_response(user_message)
            return JsonResponse({'response': response})
        
        return JsonResponse({'error': 'Empty message'}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)


def search(request):
    query = request.GET.get('q', '')
    products = []
    if query:
        products = Product.objects.filter(name__icontains=query, stock__gt=0)
    
    cart = Cart(request)
    return render(request, 'search.html', {
        'products': products,
        'query': query,
        'cart_items_count': len(cart)
    })
