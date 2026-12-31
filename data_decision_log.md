Original dataset was provided by instructor, 
then was uploaded to Zenodo (record:25156331) for reproducibility
download_data.py script handles download

Stage           A useful question to resolve

Frame           What operational decision could this intelligence inform?
Inspect         What do the records measure, and what could distort the view?
Explore         What changes across distributions, groups, time, and routes?
Challenge       Does the pattern survive fair comparisons and sensitivity checks?
Communicate     What can OA conclude, and what remains worth investigating?

Notes:
    - One observation represents a reportable scheduled nonstop domestic flight operation
    - Scheduled clock times are not ordinary continuous hour measures
    - negative delay values can represent early operations
    - not every blank value indicate bad data, an actual arrival time may be “not applicable”, and delay-cause
        fields depend on reporting conditions. Distinguish structural blanks, unknown values, and
        errors. Never automatically drop incomplete rows or turn blanks into zeros; explain
        how your treatment affects conclusions.
    - records per month, field types, missingness by relevant flags, unexpected categories, implausible values, and gaps
        in coverage. Investigate suspicious subsets. Be cautious about duplicate detection: a
        flight number alone is not a unique key. Check calculated annual results against correctly
        matched official summaries where feasible, remembering that definitions and inclusion
        rules may differ.


Portions of code creation/debugging were assisted by an AI tool
all code was reviewed and verified by group members


Question 1 Core fields chosen
- Time / holiday windows                    : FlightDate, Month, DayofMonth, DayOfWeek
- Haul Definition (Short, medium, long)     : Distance
- Cancellation / diversion outcomes         : Cancelled, CancellationCode, Diverted
- Arrival delay outcome                     : ArrDelay, ArrDel15, (DepDelay, DepDel15)
- Delay categories                          : CarrierDelay, WeatherDelay, NASDelay, SecurityDelay, LateAircraftDelay
- Validation / grouping                     : Reporting_Airline, Origin, Dest, Flight_Number_Reporting_Airline
- Scheduled vs actual times                 : CRSDepTime, CRSArrTime, DepTime, ArrTime


1) Haul definition was based on distance, a continuous variable

The number of bins chosen = 3, is a hyperparameter
To avoid relying solely on arbitrary discretization, examined a histogram and ECDF based on Distance and ArrDelay
Cut points were chosen using (a) operational convention, (b) the observed distance distribution (ECDF/band shares), and (c) a sensitivity check across alternative cut schemes (e.g., 400/1200 and 500/1000/1500). 
Directional conclusions did not depend on the exact cutoffs.

Distance without binning against ArrDelay
What counts as a valid ArrDelay:
    the defensible population is:
    Cancelled == 0          (no arrival occures when cancelled)
    Diverted == 0           (blank or not comparable to scheduled destination when diverted)
    ArrDelay is not blank   (if not cancelled or diverted and still blank, unknown)
    ArrDelay negative = early arrival

binning compared at
Scheme	             Proportions (S / M / L)	   
500–1500	         33.4% / 53.5% / 13.1%
495–940 (tertiles)	 33.2% / 31.6% / 35.2%
750–1250 (fuchsia)	 52.6% / 29.5% / 18.0%

A combination was chosen using Industry-referenced thresholds and Data-driven thresholds at
500-1250             33.4% / 48.6% / 18.0%


Routes are made to be Undirected (A-B is the same as B-A)

Short-haul is over-represented in flights. 1.26× the proportional frequency. Short-haul routes are, on average, flown more often per route

Medium-haul is nearly proportional (0.96×): close to balanced. It is also the largest band by both measures (~49% of flights, ~51% of routes)

Long-haul is under-represented in flights. 0.79× proportional. Long-haul has a broad network of distinct city pairs, but each route is operated less frequently

