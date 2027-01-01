Original dataset was provided by instructor, 
then was uploaded to Zenodo (record:25156331) for reproducibility
download_data.py script handles download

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

