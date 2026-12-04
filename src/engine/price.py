import json
import sys
from datetime import date
from decimal import Decimal, localcontext, ROUND_HALF_UP

FACE = Decimal('100')
CENT = Decimal('0.01')
POLICIES = [
    {'title':'ACT/ACT ISDA', 'text':'Actual/Actual ISDA splits the accrual period at calendar-year boundaries. Actual days in each year are divided by 365 or 366 for leap years.'},
    {'title':'ACT/365F', 'text':'Actual/365 Fixed divides the actual calendar-day count by 365, including periods that cross a leap day.'},
    {'title':'30/360 US', 'text':'30/360 US adjusts day numbers under the US bond-basis rule, then divides the 360-day year count by 360.'},
    {'title':'Clean and dirty price', 'text':'Dirty price includes accrued coupon interest. Clean price excludes accrued interest: clean price equals dirty price minus accrued interest.'},
    {'title':'Yield convention', 'text':'The engine uses a nominal annual yield compounded at the coupon frequency. Each remaining coupon and principal cash flow is discounted separately.'}
]

def day_count_30_360(start, end):
    import calendar
    d1, d2 = start.day, end.day
    start_feb_end = start.month == 2 and d1 == calendar.monthrange(start.year, 2)[1]
    end_feb_end = end.month == 2 and d2 == calendar.monthrange(end.year, 2)[1]
    if start_feb_end: d1 = 30
    if start_feb_end and end_feb_end: d2 = 30
    if d1 == 31: d1 = 30
    if d2 == 31 and d1 >= 30: d2 = 30
    return Decimal((end.year-start.year)*360 + (end.month-start.month)*30 + d2-d1) / Decimal(360)

def year_fraction(start, end, convention):
    if end < start: return -year_fraction(end, start, convention)
    if convention == '30/360 US': return day_count_30_360(start, end)
    if convention == 'ACT/365F': return Decimal((end-start).days) / Decimal(365)
    if convention != 'ACT/ACT ISDA': raise ValueError('Unsupported day-count convention')
    total = Decimal(0); cursor = start
    while cursor < end:
        boundary = date(cursor.year + 1, 1, 1)
        stop = min(end, boundary)
        days_in_year = 366 if (date(cursor.year, 12, 31)-date(cursor.year, 1, 1)).days + 1 == 366 else 365
        total += Decimal((stop-cursor).days) / Decimal(days_in_year)
        cursor = stop
    return total

def add_months(d, months):
    idx = d.year*12 + d.month - 1 + months
    year, month0 = divmod(idx, 12); month = month0+1
    import calendar
    return date(year, month, min(d.day, calendar.monthrange(year, month)[1]))

def retrieve(query):
    terms = set(w.lower().strip('.,:?') for w in query.split() if len(w) > 2)
    ranked = []
    for p in POLICIES:
        words = set((p['title']+' '+p['text']).lower().replace('/', ' ').split())
        score = len(terms & words) / max(1, len(terms))
        if score: ranked.append((score, p))
    ranked.sort(key=lambda x: x[0], reverse=True)
    return [{'title':p['title'], 'excerpt':p['text'], 'relevance':round(score, 3)} for score,p in ranked[:2]]

def money(x): return str(x.quantize(CENT, rounding=ROUND_HALF_UP))

def number(value, label, minimum, maximum):
    try:
        result = Decimal(str(value))
    except ArithmeticError:
        raise ValueError(f'{label} must be a number') from None
    if not result.is_finite() or not minimum <= result <= maximum:
        raise ValueError(f'{label} must be finite and between {minimum} and {maximum}')
    return result

def price(inp):
    try:
        settle = date.fromisoformat(inp['settlement_date']); maturity = date.fromisoformat(inp['maturity_date'])
        coupon = number(inp['coupon_rate'], 'Coupon (%)', 0, 100) / 100
        y = number(inp['yield_pct'], 'Yield (%)', -10, 100) / 100
        frequency = number(inp['frequency'], 'Frequency', 1, 12)
        convention = inp['day_count']
    except Exception as e: raise ValueError(f'Invalid or missing input: {e}')
    if maturity <= settle: raise ValueError('Maturity must be after settlement')
    if frequency not in (1,2,4,12): raise ValueError('Frequency must be 1, 2, 4 or 12')
    frequency = int(frequency)
    if settle.year < 2 or maturity.year >= 9999 or (maturity-settle).days > 36525:
        raise ValueError('Supported maturity horizon is at most 100 years, within years 2 to 9998')
    if y / frequency <= -1: raise ValueError('Yield per coupon period must be greater than -100%')
    if coupon < 0: raise ValueError('Coupon rate cannot be negative')
    if convention not in ('ACT/ACT ISDA','ACT/365F','30/360 US'): raise ValueError('Unsupported day-count convention')
    with localcontext() as ctx:
        ctx.prec = 34
        import calendar
        months = 12 // frequency
        is_eom = maturity.day == calendar.monthrange(maturity.year, maturity.month)[1]
        dates = [maturity]; step = 1
        while True:
            d = add_months(maturity, -months * step)
            if is_eom:
                target = d.year, d.month
                d = date(d.year, d.month, calendar.monthrange(*target)[1])
            dates.append(d)
            if d <= settle: break
            step += 1
        dates.sort()
        future = [d for d in dates if d > settle]
        if not future: raise ValueError('No future cash flows')
        next_coupon = future[0]
        prev_coupon = max((d for d in dates if d <= settle), default=add_months(next_coupon, -months))
        full_period = year_fraction(prev_coupon, next_coupon, convention)
        if full_period <= 0: raise ValueError('Coupon period has non-positive year fraction')
        coupon_cash = FACE * coupon / Decimal(frequency)
        accrued = coupon_cash * year_fraction(prev_coupon, settle, convention) / full_period
        elapsed = year_fraction(prev_coupon, settle, convention) / full_period
        weighted_time = Decimal(0)
        weighted_curve = Decimal(0)
        factor = 1 + y / frequency
        flows = []; dirty = Decimal(0)
        for flow_index, pay_date in enumerate(future):
            interest = coupon_cash
            principal = FACE if pay_date == maturity else Decimal(0)
            exponent = Decimal(flow_index + 1) - elapsed
            discount = (Decimal(1) + y / Decimal(frequency)) ** (-exponent)
            pv = (interest + principal) * discount
            dirty += pv
            weighted_time += pv * exponent
            weighted_curve += pv * exponent * (exponent + 1)
            flows.append({'date':pay_date.isoformat(), 'coupon':money(interest), 'principal':money(principal), 'discount_periods':str(exponent.quantize(Decimal('0.000001'))), 'present_value':money(pv)})
        clean = dirty - accrued
        bp = Decimal('0.0001')
        def reprice(yy):
            base = 1 + yy / frequency
            discount = base ** (elapsed - 1)
            total = Decimal(0)
            for dt in future:
                total += (coupon_cash + (FACE if dt == maturity else 0)) * discount
                discount /= base
            return total
        down, up = reprice(y-bp), reprice(y+bp)
        base_qty = number(inp.get('base_quantity', 1000), 'Base quantity', 0, 10**12)
        ref_price = number(inp.get('reference_price', 100), 'Reference price', CENT, 10**9)
        elasticity = number(inp.get('elasticity', 1), 'Elasticity', 0, 10)
        if ref_price <= 0 or base_qty < 0 or elasticity < 0: raise ValueError('Reference price must be positive; quantity and elasticity must be non-negative')
        quantity = base_qty * (clean/ref_price) ** (-elasticity) if clean > 0 else Decimal(0)
        implied = None
        if 'target_clean_price' in inp:
            target = number(inp['target_clean_price'], 'Target clean price', CENT, 10**9) + accrued
            low, high = Decimal('-0.10'), Decimal(1)
            if not reprice(high) <= target <= reprice(low):
                raise ValueError('Target price is outside the supported yield range')
            for _ in range(45):
                mid = (low + high) / 2
                if reprice(mid) > target: low = mid
                else: high = mid
            implied = format((low + high) * 50, '.6f')
        return {
            'clean_price':money(Decimal(money(dirty)) - Decimal(money(accrued))), 'dirty_price':money(dirty), 'accrued_interest':money(accrued),
            'modified_duration':format(weighted_time / (dirty * frequency * factor), '.6f'),
            'convexity':format(weighted_curve / (dirty * (frequency * factor)**2), '.6f'),
            'implied_yield_pct':implied,
            'face_value':'100.00', 'yield_pct':str(Decimal(str(inp['yield_pct']))), 'day_count':convention,
            'cash_flows':flows, 'sensitivity':{'yield_down_1bp':money(down),'yield_up_1bp':money(up),'price_change_per_bp':money((down-up)/2)},
            'demand':{'base_quantity':str(base_qty),'reference_price':str(ref_price),'elasticity':str(elasticity),'quantity_at_clean_price':format(quantity,'.2f')},
            'policy_evidence':retrieve(f'{convention} clean dirty price yield discount convention')
        }

if __name__ == '__main__':
    if '--worker' in sys.argv:
        for line in sys.stdin:
            try:
                reply = {'value':price(json.loads(line))}
            except (ValueError, TypeError, ArithmeticError) as exc:
                reply = {'error':str(exc) if isinstance(exc, ValueError) else 'Unsupported numeric input'}
            print(json.dumps(reply), flush=True)
        sys.exit(0)
    try: print(json.dumps(price(json.load(sys.stdin))))
    except Exception as exc:
        print(json.dumps({'error':str(exc)})); sys.exit(2)

