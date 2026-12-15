# Monolithic Architecture Explanation

## Architecture Used
Monolithic Architecture.

## Components

1. Customer / Browser:
   Accesses the food ordering application.

2. Frontend:
   HTML templates and CSS provide the user interface.

3. Backend:
   A single Flask application handles all eight features.

4. Database:
   SQLite stores application data in a shared database.

## Eight Features

1. User Management
2. Restaurant Management
3. Menu Management
4. Shopping Cart
5. Order Management
6. Payment Management
7. Order Tracking
8. Delivery Management

## Working

The customer interacts with the frontend.
The frontend communicates with the Flask application.
The Flask application processes requests and accesses
the shared SQLite database.

All eight features are integrated into one application.

## Conclusion

The Online Food Ordering System follows Monolithic
Architecture because all application features are
developed and managed within a single Flask application.