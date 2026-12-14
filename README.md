# Pension Planner
Requires Python 3.10 or later.

## Linux / macOS
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
## Windows PowerShell
```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```
Open the local URL shown in the terminal (normally http://localhost:8501).
All projections run locally. The starting date is January 2027. Inputs reset to defaults when a new session begins. Excel export contains calculated values, not live formulas.

---

What I particularly like about this Pension Planner is how much functionality it delivers with relatively little code. The entire application is written in Python, including the user interface, financial calculations, interactive charts and Excel export.

## 1. Application architecture

The application uses a **lightweight, modular monolithic architecture**, with a separation between the financial calculation engine and the user interface.

```mermaid
flowchart TD
    A["🌐 Web Browser"] <--> B["Streamlit<br/>User Interface"]
    B <--> C["app.py<br/>Application Controller"]
    C <--> D["model.py<br/>Financial Calculation Engine"]
    C --> E["Pandas<br/>Data Processing"]
    E --> F["Plotly<br/>Interactive Charts"]
    E --> G["OpenPyXL<br/>Excel Generation"]
    E --> H["CSV Export"]
    F --> B
    G --> B
    H --> B

    style A fill:#334155,color:#fff
    style B fill:#ff4b4b,color:#fff
    style C fill:#2563eb,color:#fff
    style D fill:#059669,color:#fff
    style E fill:#4338ca,color:#fff
    style F fill:#0891b2,color:#fff
    style G fill:#15803d,color:#fff
    style H fill:#64748b,color:#fff
```

Everything runs locally on your computer.

There is currently no requirement for:

- A separate frontend application
- A separate REST API
- A database
- A cloud server
- Custom JavaScript or CSS
- Microsoft Excel to generate the workbook

## 2. Project structure

Your project is remarkably compact.

```text
pension_planner/
│
├── app.py             # User interface and application logic
├── model.py           # Financial calculation engine
├── requirements.txt   # Python dependencies
├── README.md          # Installation instructions
│
└── .venv/             # Isolated Python environment
```

| File | Responsibility |
|---|---|
| [app.py](./app.py) | Coordinates the dashboard, inputs, calculations, charts and downloads |
| [model.py](./model.py) | Calculates pension projections and retirement goals |
| [requirements.txt](./requirements.txt) | Defines the external libraries required |
| [README.md](./README.md) | Explains how to install and run the application |
| `.venv` | Keeps the project's installed packages isolated from your operating system |

The important architectural decision is the separation of `model.py` from `app.py`. You could reuse the financial engine in a completely different application without rewriting its core calculations.

---

## 3. The technology stack

| Technology | Role | Responsibility |
|---|---|---|
| **Python** | Programming language | Business logic and calculations |
| **Streamlit** | Web application framework | User interface and interactivity |
| **Pandas** | Data processing | Tables, data manipulation and exports |
| **Plotly** | Data visualisation | Interactive graphs and charts |
| **OpenPyXL** | Excel engine | Creating and formatting Excel workbooks |

Let's look at each in more detail.

---

## 4. Streamlit — The user interface

[Streamlit](https://streamlit.io/) is a Python framework designed for building interactive web applications and analytical dashboards.

It is responsible for most of what you see when you open the Pension Planner.

### What Streamlit does in your application

- Creates the sidebar.
- Displays input fields and sliders.
- Displays financial metrics.
- Creates the progress bar.
- Organises content into tabs and columns.
- Displays charts and tables.
- Handles button clicks.
- Manages session state.
- Provides file downloads.
- Runs the local web server.

### Example from your application

```python
import streamlit as st

st.set_page_config(
    page_title='Pension Planner',
    page_icon='📈',
    layout='wide'
)

st.title('Pension Planner')
```

Those few lines configure the page and display the application title.

Creating a financial metric is equally simple.

```python
st.metric(
    'Projected retirement fund',
    money(balance)
)
```

Streamlit takes care of rendering the corresponding interface in your browser.

### How Streamlit handles interactivity

One of the most interesting aspects of Streamlit is its execution model.

When you change your annual investment return from 10.0% to 11%, the following happens:

```mermaid
flowchart LR
    A["Change slider"] --> B["Update session state"]
    B --> C["Rerun app.py"]
    C --> D["Recalculate pension"]
    D --> E["Regenerate charts"]
    E --> F["Update dashboard"]

    style A fill:#ff4b4b,color:#fff
    style D fill:#059669,color:#fff
    style F fill:#2563eb,color:#fff
```

Streamlit automatically reruns the Python script when you change an input.

This is why you don't need a **Calculate** button after every modification.

### Session state

Your application uses:

```python
st.session_state
```

This remembers your inputs between reruns.

For example:

```python
st.session_state["avc"] = 500
```

The application remembers this value while your session remains active.

Currently, there is no permanent storage. A new session starts with the default assumptions.

---

## 5. Python — The financial calculation engine

The heart of your application is [model.py](./model.py).

Interestingly, this file only requires Python's standard library.

```python
from dataclasses import dataclass, replace
```

It contains three main components.

| Component | Purpose |
|---|---|
| `Plan` | Holds your retirement assumptions |
| `project()` | Calculates your pension growth |
| `goal()` | Determines what is required to reach your target |

### The Plan object

Your application uses a Python `dataclass` to represent a pension plan.

```python
@dataclass
class Plan:
    balance: float = 0.0
    employer: float = 3000.0
    employee: float = 1000.0
    avc: float = 500.0
    years: int = 40
    months: int = 0
    growth: float = 10.0
    raise_rate: float = 3
    avc_raise: float = 5
    inflation: float = 4.5
    withdrawal: float = 4
    target: float = 30000000
```

This creates a structured object containing all the assumptions required for your projection.

You can create a pension plan with:

```python
p = Plan()
```

Or create an alternative scenario:

```python
p = Plan(
    growth=12,
    avc=6000,
    years=20
)
```

### The projection engine

The `project()` function performs the actual compound growth calculations.

It first converts the effective annual investment return into a monthly return.

```python
rate = (1 + p.growth / 100)**(1 / 12) - 1
```

It then calculates the pension balance month by month.

```python
b = b * (1 + rate) + monthly
```

Mathematically, the monthly calculation is:

$$
B_{n+1} = B_n(1+r) + C_n
$$

Where:

- $B_n$ is the current pension balance.
- $r$ is the monthly investment return.
- $C_n$ is the monthly contribution.

For your default 40-year projection, the application performs **480 monthly calculations** for each projection.

It also accounts for annual contribution increases and separate AVC increases.

The function returns four results.

```python
balance, paid, rows, points = project(p)
```

| Result | Description |
|---|---|
| `balance` | Final projected pension balance |
| `paid` | Total new contributions |
| `rows` | Annual breakdown |
| `points` | Monthly projection history |

### The goal-seeking engine

The `goal()` function is particularly interesting.

It calculates:

- The required starting AVC to achieve your target.
- The required investment return to achieve your target.

For the required investment return, it uses an algorithm called **binary search**, also known as the bisection method.

It starts with a range of 0% to 50% and repeatedly narrows that range.

```text
Is the projected balance sufficient?

              25%
             /   \
          Lower  Higher
           /
        12.5%
        /   \
     Lower  Higher
             \
            18.75%
               ...
```

It repeats this process 50 times to obtain a precise numerical result.

This is conceptually similar to Excel's Goal Seek functionality.

---

## 6. Pandas — The data processing layer

[Pandas](https://pandas.pydata.org/) is a Python library for working with structured data.

Its primary data structure is called a **DataFrame**.

You can think of a DataFrame as a programmable Excel table held in memory.

### Example

Your financial engine produces annual projection records. Pandas converts those records into a structured table.

```python
annual = pd.DataFrame(
    rows,
    columns=[
        'Year',
        'Months',
        'Opening',
        'AVC',
        'Monthly',
        'Contributions',
        'Growth',
        'Closing'
    ]
)
```

The resulting structure looks something like this, using the default assumptions.

| Year | Opening | Contributions | Growth | Closing |
|---|---:|---:|---:|---:|
| 2027 | R0.00 | R54,000.00 | R2,432.41 | R56,432.41 |
| 2028 | R56,432.41 | R55,740.00 | R8,154.03 | R120,326.45 |
| 2029 | R120,326.45 | R57,538.20 | R14,624.44 | R192,489.09 |

### Where Pandas is used in your application

| DataFrame | Purpose |
|---|---|
| `df` | Monthly pension growth history |
| `composition` | Breakdown of the final pension balance |
| `s` | Comparison of investment return scenarios |
| `annual` | Annual pension projections |

### Date manipulation

Pandas also converts your monthly calculation numbers into calendar dates.

```python
df['Date'] = (
    pd.to_datetime('2027-01-01')
    + df.Month.map(lambda m: pd.DateOffset(months=m))
)
```

This converts data like:

| Month | Date |
|---:|---|
| 0 | January 2027 |
| 1 | February 2027 |
| 2 | March 2027 |
| 12 | January 2028 |
| 480 | January 2067 |

Plotly can then display meaningful dates on your growth chart.

### CSV generation

Pandas also makes exporting data exceptionally simple.

```python
annual.to_csv(index=False)
```

That single line converts your annual projection into CSV format.

**Pandas acts as the bridge between your financial calculation engine, your charts, your dashboard tables and your exported files.**

---

## 7. Plotly — The interactive visualisation layer

[Plotly](https://plotly.com/python/) is responsible for the interactive charts.

Your application uses Plotly Express, which provides a concise interface for creating charts.

```python
import plotly.express as px
```

### Your application uses three chart types

| Chart | Plotly function | Purpose |
|---|---|---|
| Line chart | `px.line()` | Pension growth over time |
| Doughnut chart | `px.pie()` | Composition of the final pension fund |
| Bar chart | `px.bar()` | Comparison of investment returns |

### Growth chart

```python
fig = px.line(
    df,
    x='Date',
    y=['Pension', 'Capital'],
    labels={
        'value': 'ZAR',
        'variable': 'Series'
    }
)
```

This creates the two lines representing:

- Your projected pension balance.
- Your starting balance plus accumulated contributions.

The difference between those lines represents investment growth.

Your retirement target is then added separately.

```python
fig.add_hline(
    y=p.target,
    line_dash='dash',
    annotation_text='Retirement target'
)
```

Streamlit displays the completed chart.

```python
st.plotly_chart(fig)
```

### Doughnut chart

```python
px.pie(
    composition,
    names='Source',
    values='Amount',
    hole=.55
)
```

This displays the distribution between your starting balance, new contributions and investment growth.

### Why the charts feel so interactive

Plotly provides browser-based functionality such as:

- Hovering over individual data points.
- Zooming into a particular period.
- Panning across a graph.
- Hiding and displaying individual series.
- Downloading chart images.

Plotly handles the chart interactivity, while Streamlit handles the application interactivity.

---

## 8. OpenPyXL — The Excel generation engine

[OpenPyXL](https://openpyxl.readthedocs.io/) is a Python library for reading, creating and modifying Excel workbooks.

In your application, it works together with Pandas to generate the downloadable Excel file.

### How the export works

```mermaid
flowchart TD
    A["Financial calculations"] --> B["Pandas DataFrames"]
    B --> C["Pandas ExcelWriter"]
    C --> D["OpenPyXL"]
    D --> E["Create worksheets"]
    E --> F["Apply formatting"]
    F --> G["Excel workbook in memory"]
    G --> H["Streamlit download button"]

    style B fill:#4338ca,color:#fff
    style D fill:#15803d,color:#fff
    style H fill:#ff4b4b,color:#fff
```

Your code starts by creating a virtual file in memory.

```python
buffer = io.BytesIO()
```

It then creates an Excel workbook.

```python
with pd.ExcelWriter(
    buffer,
    engine='openpyxl'
) as writer:
```

### Your generated Excel workbook

```text
pension_projection.xlsx
│
├── Annual projection
├── Assumptions
└── Scenarios
```

Pandas writes the data into the worksheets.

```python
annual.to_excel(
    writer,
    sheet_name='Annual projection',
    index=False
)
```

OpenPyXL gives the application control over the Excel-specific formatting.

For example, freezing the header row:

```python
ws.freeze_panes = 'A2'
```

Enabling filters:

```python
ws.auto_filter.ref = ws.dimensions
```

Formatting currency in South African rand:

```python
cell.number_format = '"R"#,##0.00'
```

The application also automatically adjusts column widths.

Finally, Streamlit makes the workbook available for download.

```python
st.download_button(
    'Download Excel workbook',
    buffer.getvalue(),
    'pension_projection.xlsx'
)
```

One important detail is that the current Excel workbook contains **calculated values rather than live Excel formulas**. Changing an assumption inside the downloaded workbook will therefore leave the projected figures unchanged.

---

## 9. How everything works together

Imagine you increase your monthly AVC from R500 to R1,000.

| Step | Technology | Action |
|---:|---|---|
| 1 | Streamlit | Captures your new AVC |
| 2 | Streamlit | Updates session state and reruns the application |
| 3 | Python | Creates an updated `Plan` object |
| 4 | Python | Recalculates the monthly pension projection |
| 5 | Python | Recalculates income, inflation adjustments and retirement goals |
| 6 | Pandas | Rebuilds the projection and scenario tables |
| 7 | Plotly | Regenerates the interactive charts |
| 8 | OpenPyXL | Prepares the updated Excel workbook |
| 9 | Streamlit | Displays the updated dashboard and downloads |

All of this happens automatically.

---

## 10. What architectural pattern is this?

The closest established pattern is a simplified **Model-View-Controller (MVC)** architecture, with the View and Controller combined in `app.py`.

| MVC component | Implementation | Responsibility |
|---|---|---|
| **Model** | `model.py` | Pension assumptions and financial projections |
| **View** | Streamlit and Plotly | Displaying information |
| **Controller** | `app.py` | Handling inputs and coordinating calculations |

It isn't a strict MVC implementation. Some financial calculations, including inflation adjustments and estimated retirement income, still reside in `app.py`.

The application also follows a useful software engineering principle called **separation of concerns**. Each library has a distinct responsibility.

## 11. Why this architecture works so well

| Advantage | Benefit |
|---|---|
| Pure Python application | Only one programming language to maintain |
| Modular calculation engine | Financial logic can be reused and independently tested |
| Local execution | Financial projections are processed on your computer |
| Reactive interface | Changes are reflected automatically |
| In-memory processing | No database configuration is required |
| Small codebase | Easy to understand and extend |
| Open-source libraries | No commercial software licences required for these components |
| Cross-platform | Can run on Linux, Windows and macOS |

## 12. How the architecture could evolve

If you wanted to develop this into a more comprehensive retirement planning application, I would gradually introduce additional modules.

```text
pension_planner/
│
├── app.py
│
├── models/
│   ├── pension.py
│   ├── inflation.py
│   ├── taxation.py
│   └── retirement_income.py
│
├── services/
│   ├── projection_service.py
│   ├── scenario_service.py
│   └── export_service.py
│
├── components/
│   ├── sidebar.py
│   ├── charts.py
│   └── metrics.py
│
├── database/
│   └── pension.db
│
├── tests/
│   └── test_projections.py
│
├── requirements.txt
└── README.md
```

This would support capabilities such as:

- Saving and loading pension plans using SQLite.
- Tracking actual monthly pension balances against projections.
- Comparing multiple retirement strategies.
- Modelling South African retirement taxation.
- Monte Carlo simulations for investment uncertainty.
- Post-retirement drawdown modelling.
- Automated financial reports.
- Unit testing of financial calculations.

I'd keep the current architecture for now. Its simplicity is one of its greatest strengths.

**The beauty of this technology stack is that it allows you to concentrate on the financial model while four specialised libraries handle the surrounding application functionality.**
