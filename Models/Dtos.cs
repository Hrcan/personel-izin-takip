namespace PersonelIzinTakip.Models;

public record TeamDto(
    int Id,
    string Name,
    string Color,
    int MaxConcurrentLeaves,
    int EmployeeCount,
    int AdminCount,
    int ActiveLeaveCount
);

public record CreateTeamRequest(
    string Name,
    string? Color,
    int? MaxConcurrentLeaves
);

public record UpdateTeamRequest(
    string Name,
    string? Color,
    int? MaxConcurrentLeaves
);

public record EmployeeDto(
    int Id,
    string FullName,
    string Title,
    int TeamId,
    string TeamName,
    string TeamColor,
    bool IsAdmin,
    bool IsActive
);

public record CreateEmployeeRequest(
    string FullName,
    string? Title,
    int TeamId,
    bool IsAdmin
);

public record UpdateEmployeeRequest(
    string FullName,
    string? Title,
    int TeamId,
    bool IsAdmin,
    bool? IsActive
);

public record LeaveRequestDto(
    int Id,
    int EmployeeId,
    string EmployeeName,
    string EmployeeTitle,
    bool EmployeeIsAdmin,
    int TeamId,
    string TeamName,
    string TeamColor,
    DateOnly StartDate,
    DateOnly EndDate,
    int DayCount,
    string LeaveType,
    string Note,
    string Status,
    DateTime CreatedAt
);

public record CreateLeaveRequest(
    int EmployeeId,
    DateOnly StartDate,
    DateOnly EndDate,
    string? LeaveType,
    string? Note
);

public record UpdateLeaveRequest(
    DateOnly StartDate,
    DateOnly EndDate,
    string? LeaveType,
    string? Note,
    string? Status
);

public record UpdateLeaveStatusRequest(string Status);

public record ConflictEntryDto(
    int LeaveId,
    int EmployeeId,
    string EmployeeName,
    string LeaveType,
    string Status,
    DateOnly StartDate,
    DateOnly EndDate
);

public record DateConflictDto(
    DateOnly Date,
    int TeamId,
    string TeamName,
    string TeamColor,
    int MaxAllowed,
    int Count,
    List<ConflictEntryDto> Entries
);

public record CreateLeaveResponse(
    LeaveRequestDto Leave,
    List<DateConflictDto> Conflicts
);
