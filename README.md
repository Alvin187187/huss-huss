# RTU Huss, Huss, Hustle

**A desktop marketplace prototype for products and services offered by the Rizal Technological University (RTU) community.**

This project responds to Proposal #3: students already sell products and freelance to support their studies and develop their skills, but discovery and customer requests are spread across social media, group chats, and word of mouth. Buyers also have no single place to browse RTU student offerings. That fragmentation can make it harder for student entrepreneurs and freelancers to get noticed and keep their requests organized.

The prototype brings listings, discovery, inquiries, and order or service requests into one simple desktop application. It is intended for coursework and demonstration; it is not a live university service.

## What the app can do

- Create an account or browse as a guest.
- Add, edit, hide, show, and delete product or service listings.
- Browse listings and filter by keyword, category, and maximum price.
- Send an inquiry or record an order/service request.
- Update a request's status and review a completed request.
- View your listings, inquiries, requests, and a basic activity summary.

The welcome screen also shows three **example use cases**: a student food seller, a creative freelancer, and a campus buyer. They are illustrative journeys, not interviews or customer testimonials.

## For someone setting it up

### What you need

- A Windows computer.
- Python 3.10 or newer from [python.org](https://www.python.org/downloads/windows/).
- During installation, keep the Tcl/Tk and IDLE option enabled (it is normally selected by default). The app uses Tkinter, which comes with Python; it does not need a browser, web server, or extra Python packages.

### Install and start

1. On GitHub, choose **Code → Download ZIP** and save the ZIP file.
2. In File Explorer, right-click the ZIP and choose **Extract All**.
3. Open the extracted `huss-huss` folder.
4. Double-click `run_windows.bat`.
5. The first screen lets you create an account, sign in, or browse as a guest.

If Windows asks which app to use for the `.bat` file, choose **Windows Command Processor**. If an error says Python is not installed, install Python from python.org, close and reopen the folder, then try again. If the error mentions Tkinter, rerun the Python installer, choose **Modify**, and enable **Tcl/Tk and IDLE**.

### Create an account

1. Choose **Create an account**.
2. Enter your name, email address, role, and a password of at least 8 characters.
3. Confirm the password and choose **Create account**.
4. Add a listing from the marketplace using **Add a listing**.

This local prototype does not verify that an email belongs to RTU. Use a password you do not use for another account. Do not enter sensitive personal information.

### Use the marketplace

- **Browse as guest** lets you look through public listings. Sign in before publishing, contacting a seller, or viewing your own activity.
- Use the search field, category selector, and maximum price field to narrow listings.
- Select a listing to view its details and available actions.
- Sellers can manage their listings and update requests from **My listings** and **Orders**.
- Buyers can see their requests under **Orders** and leave a review after the seller marks a request completed.

### Your local data

The app creates `rtu_marketplace.sqlite3` in the same folder as the Python file the first time it runs. It stores accounts, listings, inquiries, requests, and reviews on that computer. To back up the app, close it and copy this database file somewhere safe. Anyone with access to the computer and database file may access or alter local app data; this is a prototype, not a secure hosted service.

## Sustainable Development Goals (SDGs)

The project is designed to **support** these goals; building the prototype does not by itself prove that any SDG target has been achieved.

- **SDG 8 — Decent Work and Economic Growth, especially Target 8.3.** The target includes productive activities, entrepreneurship, creativity, and innovation. A focused storefront and inquiry workflow can help RTU students present small business offers and freelance skills to potential customers. The app does not create jobs or guarantee income. [UN Goal 8 and targets](https://sdgs.un.org/goals/goal8)
- **SDG 9 — Industry, Innovation and Infrastructure, with a limited connection to Target 9.3.** Target 9.3 includes integrating small enterprises into markets. This prototype supports market discovery by bringing student offers into one searchable directory. It does not provide credit, loans, or access to financial services, which are also part of that target. [UN Goal 9 and targets](https://sdgs.un.org/goals/goal9)
- **SDG 10 — Reduced Inequalities, as an intended community benefit.** A shared RTU directory may make student offers easier to discover beyond a seller's existing social-media audience. The prototype has not yet been evaluated for accessibility, equitable reach, or reduced inequality, so this is an aspiration rather than a measured impact. [UN Goal 10 and targets](https://sdgs.un.org/goals/goal10)

## How this prototype relates to the proposal

The proposal describes a centralized student marketplace with profiles, storefronts, product images and portfolios, notifications, reviews, transaction records, and an administrator dashboard. This version implements a smaller desktop proof of concept: account creation/sign-in, text listings, search/filter, inquiries, request tracking, and reviews. It does **not** currently include image uploads, in-app messaging, automated notifications, payment processing, email verification, password recovery, role-based admin permissions, or online multi-user hosting.

Requests recorded by the app are coordination records, not paid orders. Buyers and sellers must arrange payment and fulfillment directly. The activity summary is not an authorization-controlled administration system.

## Technical notes

- **Language:** Python
- **Interface:** Tkinter (native desktop GUI)
- **Storage:** SQLite, in a local database file
- **External packages:** None

The account password is stored as a salted PBKDF2-HMAC-SHA256 hash. Account data stays local, there is no email verification or password reset, and this prototype has no server-side identity protection. Do not use it to store sensitive data or as a production commerce platform.

## Project files

- `rtuhuss_huss_hustle.py` — application
- `run_windows.bat` — Windows double-click launcher
- `rtu_marketplace.sqlite3` — created locally on first run; should not be uploaded

## License

No license has been selected yet. Unless the project owner adds a license, normal copyright applies and reuse is not automatically granted.
