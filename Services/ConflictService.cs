using PersonelIzinTakip.Models;

namespace PersonelIzinTakip.Services;

public static class ConflictService
{
    /// <summary>
    /// Reddedilmemiş izinler içinde, aynı ekipte aynı gün için ekip limitini (varsayılan 1)
    /// aşan tüm tarih çakışmalarını hesaplar.
    /// </summary>
    public static List<DateConflictDto> ComputeConflicts(
        IEnumerable<LeaveRequest> leaves,
        DateOnly? rangeStart = null,
        DateOnly? rangeEnd = null)
    {
        var activeLeaves = leaves
            .Where(l => l.Status != "Reddedildi" && l.Employee?.Team != null)
            .ToList();

        var bucket = new Dictionary<(int TeamId, DateOnly Date), (Team Team, List<ConflictEntryDto> Entries)>();

        foreach (var leave in activeLeaves)
        {
            var team = leave.Employee!.Team!;
            var start = rangeStart.HasValue && leave.StartDate < rangeStart.Value ? rangeStart.Value : leave.StartDate;
            var end = rangeEnd.HasValue && leave.EndDate > rangeEnd.Value ? rangeEnd.Value : leave.EndDate;

            for (var d = start; d <= end; d = d.AddDays(1))
            {
                var key = (team.Id, d);
                if (!bucket.TryGetValue(key, out var group))
                {
                    group = (team, new List<ConflictEntryDto>());
                    bucket[key] = group;
                }

                group.Entries.Add(new ConflictEntryDto(
                    leave.Id,
                    leave.EmployeeId,
                    leave.Employee.FullName,
                    leave.LeaveType,
                    leave.Status,
                    leave.StartDate,
                    leave.EndDate
                ));
            }
        }

        return bucket
            .Where(kv => kv.Value.Entries.Count > kv.Value.Team.MaxConcurrentLeaves)
            .OrderBy(kv => kv.Key.Date)
            .ThenBy(kv => kv.Value.Team.Name)
            .Select(kv => new DateConflictDto(
                kv.Key.Date,
                kv.Value.Team.Id,
                kv.Value.Team.Name,
                kv.Value.Team.Color,
                kv.Value.Team.MaxConcurrentLeaves,
                kv.Value.Entries.Count,
                kv.Value.Entries.OrderBy(e => e.EmployeeName).ToList()
            ))
            .ToList();
    }
}
