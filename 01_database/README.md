# Part 1: Northwind Database (PostgreSQL)

This folder contains the data used by the project: the famous **Northwind** sample database, adapted for PostgreSQL. It models a small import/export trading company.

<img src="ER.png" alt="Northwind ER diagram" />

## Contents

| File | Description |
|------|-------------|
| `northwind.sql` | Creates all tables and loads the sample data |
| `docker-compose.yml` | Starts PostgreSQL (with the data pre-loaded) and pgAdmin |
| `ER.png` | Entity-relationship diagram |

## Tables

| Group | Tables |
|-------|--------|
| Sales | `orders`, `order_details`, `shippers` |
| Customers | `customers`, `customer_demographics`, `customer_customer_demo` |
| Products | `products`, `categories`, `suppliers` |
| Employees | `employees`, `employee_territories`, `territories`, `region` |
| Reference | `us_states` |

Roughly: 830 orders, 2,155 order lines, 91 customers, 77 products, 8 categories, 29 suppliers, 9 employees.

## Run the database with Docker

Prerequisite: [Docker](https://www.docker.com/get-started) with Docker Compose.

```bash
docker-compose up -d
```

| Service | Address | Credentials |
|---------|---------|-------------|
| PostgreSQL | `localhost:55432` | database `northwind`, user `postgres`, password `postgres` |
| pgAdmin | http://localhost:5050 | email `pgadmin4@pgadmin.org`, password `postgres` |

The database is created and filled automatically from `northwind.sql` the first time the container starts.

Connect with `psql`:

```bash
psql -h localhost -p 55432 -U postgres -d northwind
```

Connect pgAdmin: add a new server with host name `db`, username `postgres`, password `postgres`.

### Stop and reset

```bash
docker-compose down        # stop the containers (data is kept)
docker-compose down -v     # stop and delete all data (it is reloaded on the next start)
```

## Run without Docker

Create a database called `northwind` in your own PostgreSQL server, then load the script:

```bash
psql -U postgres -d northwind -f northwind.sql
```

## Credit

Adapted from the open-source *northwind_psql* project.
