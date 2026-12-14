from dataclasses import dataclass, replace

@dataclass
class Plan:
    balance: float=0.0
    employer: float=3000.0
    employee: float=1000.0
    avc: float=500.0
    years: int=40
    months: int=0
    growth: float=10.0
    raise_rate: float=3
    avc_raise: float=5
    inflation: float=4.5
    withdrawal: float=4
    target: float=30000000

    @property
    def duration(self): return self.years*12+self.months

def project(p):
    b=p.balance; paid=0; rows=[]; points=[dict(Month=0,Pension=b,Capital=b)]
    rate=(1+p.growth/100)**(1/12)-1
    for start in range(0,p.duration,12):
        year=start//12; count=min(12,p.duration-start); opening=b
        avc=p.avc*(1+p.avc_raise/100)**year
        monthly=(p.employer+p.employee)*(1+p.raise_rate/100)**year+avc
        for j in range(count):
            b=b*(1+rate)+monthly; paid+=monthly
            points.append(dict(Month=start+j+1,Pension=b,Capital=p.balance+paid))
        rows.append(dict(Year=2027+year,Months=count,Opening=opening,AVC=avc,Monthly=monthly,Contributions=monthly*count,Growth=b-opening-monthly*count,Closing=b))
    return b,paid,rows,points

def goal(p):
    if not p.duration: return None,None
    zero=project(replace(p,avc=0))[0]; unit=project(replace(p,avc=1))[0]-zero
    avc=max(0,(p.target-zero)/unit)
    lo,hi=0.,50.
    if project(replace(p,growth=hi))[0]<p.target: return avc,None
    for _ in range(50):
        mid=(lo+hi)/2
        if project(replace(p,growth=mid))[0]>=p.target: hi=mid
        else: lo=mid
    return avc,hi
