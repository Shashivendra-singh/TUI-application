
# 🛡️ CodeVigil Audit Report

**Target Repository:** `https://github.com/Brocoder07/Libro-API`

## 📊 Scan Metrics
- **CRITICAL Issues:** <span style="color:red">0</span>
- **HIGH Issues:** <span style="color:orange">0</span>
- **Total Issues Found:** 15

## 💸 LLM Cost & Token Usage
- **Input Tokens:** 20,715
- **Output Tokens:** 4,210
- **Estimated Cloud Cost:** **$0.0038** *(Saved by using Open-Weight local execution)*

---

## 📁 Detailed Findings by Directory

### 📄 File: `libro_api/database.py`
#### <span style='color:black'>[MEDIUM]</span> SQLAlchemy echo enabled in production
- **Category:** General | **Impact:** Function

**Description:**
The SQLAlchemy engine is initialized with 'echo=True', which logs all SQL queries to stdout. In production environments, this can lead to sensitive information leakage in logs.

**Suggested Fix:**
```python
Set 'echo=False' in production environments using a configuration setting or environment variable.
```

#### <span style='color:black'>[LOW]</span> Missing type hints
- **Category:** General | **Impact:** Function

**Description:**
The function get_db lacks explicit type hints for its signature, reducing code readability and static analysis effectiveness.

**Suggested Fix:**
```python
Add type hints to the function definition, e.g., 'def get_db() -> Generator[Session, None, None]:'.
```

---

### 📄 File: `libro_api/schemas.py`
#### <span style='color:black'>[MEDIUM]</span> Mutable default argument in Pydantic schema
- **Category:** General | **Impact:** Function

**Description:**
The 'loans' field in the 'Book' model uses an empty list as a default argument, which can lead to shared state across instances if not handled correctly by Pydantic's internal logic, and is generally considered an anti-pattern in Python.

**Suggested Fix:**
```python
Use 'Field(default_factory=list)' from pydantic to ensure each instance gets a new list.
```

#### <span style='color:black'>[MEDIUM]</span> Mutable default argument in Pydantic schema
- **Category:** General | **Impact:** Function

**Description:**
The 'loans' field in the 'User' model uses an empty list as a default argument.

**Suggested Fix:**
```python
Use 'Field(default_factory=list)' from pydantic to ensure each instance gets a new list.
```

#### <span style='color:black'>[LOW]</span> Use of string type for enum field
- **Category:** General | **Impact:** Function

**Description:**
The 'status' field in 'LoanBase' is defined as a 'str' rather than the 'LoanStatus' enum defined later in the file. This permits arbitrary string values instead of enforcing valid status transitions.

**Suggested Fix:**
```python
Change the type hint of 'status' to 'LoanStatus' to enforce validation at the schema level.
```

---

### 📄 File: `libro_api/main.py`
#### <span style='color:black'>[MEDIUM]</span> Business Logic in API Layer
- **Category:** General | **Impact:** Function

**Description:**
User existence check logic is implemented directly inside the route function 'create_user' instead of delegating to a service or CRUD layer.

**Suggested Fix:**
```python
Move the existence check query logic into the 'crud.create_user' or a service function to maintain proper separation of concerns.
```

#### <span style='color:black'>[MEDIUM]</span> Data Access Logic in API Layer
- **Category:** General | **Impact:** Function

**Description:**
The audit filtering logic constructs complex SQL queries directly within the route handler, bypassing a dedicated repository or service layer.

**Suggested Fix:**
```python
Encapsulate the dynamic query building for audits within a dedicated repository method or service function.
```

#### <span style='color:black'>[MEDIUM]</span> Violating SRP in Controller
- **Category:** General | **Impact:** Function

**Description:**
The 'create_user' endpoint manually queries the database for user existence instead of delegating this validation to the 'crud' or service layer.

**Suggested Fix:**
```python
Create a 'crud.get_user_by_email' or similar validation method to handle this logic outside the controller.
```

---

### 📄 File: `libro_api/crud.py`
#### <span style='color:black'>[MEDIUM]</span> Missing index on columns used in filter
- **Category:** General | **Impact:** Function

**Description:**
The 'get_books' function queries the 'Book' model filtering by 'is_deleted'. Without an index on 'is_deleted', large datasets will trigger a full table scan, impacting performance.

**Suggested Fix:**
```python
Add an index to the 'is_deleted' column in the Book model definition to optimize query performance.
```

#### <span style='color:black'>[MEDIUM]</span> Missing index on columns used in filter
- **Category:** General | **Impact:** Function

**Description:**
The 'get_users' function queries the 'User' model filtering by 'is_deleted'. Lack of indexing on this column may cause performance bottlenecks as the user table grows.

**Suggested Fix:**
```python
Add an index to the 'is_deleted' column in the User model definition.
```

#### <span style='color:black'>[MEDIUM]</span> Missing index on columns used in filter
- **Category:** General | **Impact:** Function

**Description:**
The 'get_overdue_loans' function filters by 'status' and 'due_date'. Both columns are frequently queried and should be indexed to prevent sequential scans.

**Suggested Fix:**
```python
Add a composite index or individual indexes for 'status' and 'due_date' columns on the Loan model.
```

#### <span style='color:black'>[MEDIUM]</span> Duplication of Logic
- **Category:** General | **Impact:** Function

**Description:**
Functions like 'update_book' and 'update_user' share highly similar logic for applying Pydantic updates to SQLAlchemy models, violating DRY principles.

**Suggested Fix:**
```python
Extract the update logic into a generic helper function that accepts a SQLAlchemy model instance and a dictionary of data to update.
```

#### <span style='color:black'>[LOW]</span> Mutable default argument in function signature
- **Category:** General | **Impact:** Function

**Description:**
The 'details' argument defaults to None, which is fine here, but if it were defaulted to '{}', it would be a mutable default argument shared across calls.

**Suggested Fix:**
```python
Always use None as a default value for mutable objects and initialize them inside the function body.
```

---

### 📄 File: `libro_api/models.py`
#### <span style='color:black'>[LOW]</span> Missing Type Hints
- **Category:** General | **Impact:** Function

**Description:**
Public model classes and relational properties lack explicit Python type hints, reducing IDE support and static analysis capabilities.

**Suggested Fix:**
```python
Add type hints to model attributes and relationship definitions where appropriate.
```

#### <span style='color:black'>[LOW]</span> Missing Index
- **Category:** General | **Impact:** Function

**Description:**
The 'publication_year' column in the Book model is frequently used for filtering or ordering in library systems but lacks an index, which can lead to performance degradation as the table grows.

**Suggested Fix:**
```python
Add index=True to the publication_year column definition.
```

---
