using System.Globalization;
using System.Text;
using Microsoft.EntityFrameworkCore;
using PersonelIzinTakip.Data;
using PersonelIzinTakip.Models;
using PersonelIzinTakip.Services;

var builder = WebApplication.CreateBuilder(args);

// SQLite veritabanı yolunu ContentRootPath'e göre çözümle (IIS çalışma dizini farkından etkilenmemesi için)
var rawConn = builder.Configuration.GetConnectionString("DefaultConnection") ?? "Data Source=App_Data/izin_takip.db";
var dbPath = rawConn.Replace("Data Source=", "", StringComparison.OrdinalIgnoreCase).Trim();
if (!Path.IsPathRooted(dbPath))
{
    dbPath = Path.Combine(builder.Environment.ContentRootPath, dbPath);
}
var dbDir = Path.GetDirectoryName(dbPath);
if (!string.IsNullOrEmpty(dbDir))
{
    Directory.CreateDirectory(dbDir);
}

builder.Services.AddDbContext<AppDbContext>(options =>
    options.UseSqlite($"Data Source={dbPath}"));

var app = builder.Build();

// Veritabanı ve örnek verileri (3 ekip × 20 kişi + örnek izinler) başlat
using (var scope = app.Services.CreateScope())
{
    var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
    SeedData.Initialize(db);
}

app.UseStaticFiles();

// --- SAYFA YÖNLENDİRMELERİ (Personel ve Admin ayrı adreslerde, şifresiz) ---
app.MapGet("/", async context =>
{
    context.Response.ContentType = "text/html; charset=utf-8";
    await context.Response.SendFileAsync(Path.Combine(app.Environment.WebRootPath, "index.html"));
});

app.MapGet("/personel", async context =>
{
    context.Response.ContentType = "text/html; charset=utf-8";
    await context.Response.SendFileAsync(Path.Combine(app.Environment.WebRootPath, "index.html"));
});

app.MapGet("/admin", async context =>
{
    context.Response.ContentType = "text/html; charset=utf-8";
    await context.Response.SendFileAsync(Path.Combine(app.Environment.WebRootPath, "admin.html"));
});

// --- SAĞLIK KONTROLÜ ---
app.MapGet("/api/health", async (AppDbContext db) =>
{
    var teamCount = await db.Teams.CountAsync();
    var empCount = await db.Employees.CountAsync();
    return Results.Ok(new { status = "ok", teams = teamCount, employees = empCount, time = DateTime.UtcNow });
});

// --- EKİPLER (TEAMS) ---
app.MapGet("/api/teams", async (AppDbContext db) =>
{
    var teams = await db.Teams
        .OrderBy(t => t.Name)
        .Select(t => new TeamDto(
            t.Id,
            t.Name,
            t.Color,
            t.MaxConcurrentLeaves,
            t.Employees.Count(e => e.IsActive),
            t.Employees.Count(e => e.IsActive && e.IsAdmin),
            t.Employees.SelectMany(e => e.LeaveRequests).Count(l => l.Status != "Reddedildi")
        ))
        .ToListAsync();

    return Results.Ok(teams);
});

app.MapPost("/api/teams", async (CreateTeamRequest req, AppDbContext db) =>
{
    var name = req.Name?.Trim() ?? "";
    if (string.IsNullOrWhiteSpace(name))
        return Results.BadRequest(new { error = "Ekip adı boş olamaz." });

    if (await db.Teams.AnyAsync(t => t.Name.ToLower() == name.ToLower()))
        return Results.Conflict(new { error = "Bu isimde bir ekip zaten mevcut." });

    var team = new Team
    {
        Name = name,
        Color = string.IsNullOrWhiteSpace(req.Color) ? "#2563eb" : req.Color.Trim(),
        MaxConcurrentLeaves = Math.Clamp(req.MaxConcurrentLeaves ?? 1, 1, 50)
    };

    db.Teams.Add(team);
    await db.SaveChangesAsync();

    return Results.Created($"/api/teams/{team.Id}", new TeamDto(team.Id, team.Name, team.Color, team.MaxConcurrentLeaves, 0, 0, 0));
});

app.MapPut("/api/teams/{id:int}", async (int id, UpdateTeamRequest req, AppDbContext db) =>
{
    var team = await db.Teams.FindAsync(id);
    if (team is null) return Results.NotFound(new { error = "Ekip bulunamadı." });

    var name = req.Name?.Trim() ?? "";
    if (string.IsNullOrWhiteSpace(name))
        return Results.BadRequest(new { error = "Ekip adı boş olamaz." });

    if (await db.Teams.AnyAsync(t => t.Id != id && t.Name.ToLower() == name.ToLower()))
        return Results.Conflict(new { error = "Bu isimde başka bir ekip zaten mevcut." });

    team.Name = name;
    if (!string.IsNullOrWhiteSpace(req.Color)) team.Color = req.Color.Trim();
    if (req.MaxConcurrentLeaves.HasValue) team.MaxConcurrentLeaves = Math.Clamp(req.MaxConcurrentLeaves.Value, 1, 50);

    await db.SaveChangesAsync();
    return Results.Ok(new { message = "Ekip güncellendi.", id = team.Id });
});

app.MapDelete("/api/teams/{id:int}", async (int id, AppDbContext db) =>
{
    var team = await db.Teams.Include(t => t.Employees).FirstOrDefaultAsync(t => t.Id == id);
    if (team is null) return Results.NotFound(new { error = "Ekip bulunamadı." });

    if (team.Employees.Any())
        return Results.BadRequest(new { error = $"Bu ekipte {team.Employees.Count} personel kayıtlı. Önce personelleri başka bir ekibe taşıyın veya silin." });

    db.Teams.Remove(team);
    await db.SaveChangesAsync();
    return Results.Ok(new { message = "Ekip silindi." });
});

// --- PERSONELLER (EMPLOYEES) ---
app.MapGet("/api/employees", async (int? teamId, bool? includeInactive, AppDbContext db) =>
{
    var query = db.Employees.Include(e => e.Team).AsQueryable();

    if (teamId.HasValue)
        query = query.Where(e => e.TeamId == teamId.Value);

    if (includeInactive != true)
        query = query.Where(e => e.IsActive);

    var list = await query
        .OrderBy(e => e.Team!.Name)
        .ThenByDescending(e => e.IsAdmin)
        .ThenBy(e => e.FullName)
        .Select(e => new EmployeeDto(
            e.Id,
            e.FullName,
            e.Title,
            e.TeamId,
            e.Team!.Name,
            e.Team.Color,
            e.IsAdmin,
            e.IsActive
        ))
        .ToListAsync();

    return Results.Ok(list);
});

app.MapPost("/api/employees", async (CreateEmployeeRequest req, AppDbContext db) =>
{
    var fullName = req.FullName?.Trim() ?? "";
    if (string.IsNullOrWhiteSpace(fullName))
        return Results.BadRequest(new { error = "Personel adı soyadı boş olamaz." });

    var team = await db.Teams.FindAsync(req.TeamId);
    if (team is null)
        return Results.BadRequest(new { error = "Geçerli bir ekip seçilmelidir." });

    var emp = new Employee
    {
        FullName = fullName,
        Title = req.Title?.Trim() ?? "",
        TeamId = req.TeamId,
        IsAdmin = req.IsAdmin,
        IsActive = true
    };

    db.Employees.Add(emp);
    await db.SaveChangesAsync();

    return Results.Created($"/api/employees/{emp.Id}", new EmployeeDto(
        emp.Id, emp.FullName, emp.Title, emp.TeamId, team.Name, team.Color, emp.IsAdmin, emp.IsActive
    ));
});

app.MapPut("/api/employees/{id:int}", async (int id, UpdateEmployeeRequest req, AppDbContext db) =>
{
    var emp = await db.Employees.FindAsync(id);
    if (emp is null) return Results.NotFound(new { error = "Personel bulunamadı." });

    var fullName = req.FullName?.Trim() ?? "";
    if (string.IsNullOrWhiteSpace(fullName))
        return Results.BadRequest(new { error = "Personel adı soyadı boş olamaz." });

    var team = await db.Teams.FindAsync(req.TeamId);
    if (team is null)
        return Results.BadRequest(new { error = "Geçerli bir ekip seçilmelidir." });

    emp.FullName = fullName;
    emp.Title = req.Title?.Trim() ?? "";
    emp.TeamId = req.TeamId;
    emp.IsAdmin = req.IsAdmin;
    if (req.IsActive.HasValue) emp.IsActive = req.IsActive.Value;

    await db.SaveChangesAsync();
    return Results.Ok(new EmployeeDto(
        emp.Id, emp.FullName, emp.Title, emp.TeamId, team.Name, team.Color, emp.IsAdmin, emp.IsActive
    ));
});

app.MapDelete("/api/employees/{id:int}", async (int id, AppDbContext db) =>
{
    var emp = await db.Employees.FindAsync(id);
    if (emp is null) return Results.NotFound(new { error = "Personel bulunamadı." });

    db.Employees.Remove(emp);
    await db.SaveChangesAsync();
    return Results.Ok(new { message = "Personel ve ilişkili izin kayıtları silindi." });
});

// --- İZİN TALEPLERİ (LEAVES) ---
static (DateOnly? Start, DateOnly? End) ParseMonthRange(string? month)
{
    if (string.IsNullOrWhiteSpace(month)) return (null, null);
    if (DateTime.TryParseExact(month.Trim() + "-01", "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out var dt))
    {
        var start = new DateOnly(dt.Year, dt.Month, 1);
        var end = start.AddMonths(1).AddDays(-1);
        return (start, end);
    }
    return (null, null);
}

static LeaveRequestDto ToLeaveDto(LeaveRequest l) => new(
    l.Id,
    l.EmployeeId,
    l.Employee!.FullName,
    l.Employee.Title,
    l.Employee.IsAdmin,
    l.Employee.TeamId,
    l.Employee.Team!.Name,
    l.Employee.Team.Color,
    l.StartDate,
    l.EndDate,
    l.EndDate.DayNumber - l.StartDate.DayNumber + 1,
    l.LeaveType,
    l.Note,
    l.Status,
    l.CreatedAt
);

app.MapGet("/api/leaves", async (int? teamId, int? employeeId, string? month, string? status, AppDbContext db) =>
{
    var (rangeStart, rangeEnd) = ParseMonthRange(month);

    var query = db.LeaveRequests
        .Include(l => l.Employee!)
        .ThenInclude(e => e.Team)
        .AsQueryable();

    if (teamId.HasValue)
        query = query.Where(l => l.Employee!.TeamId == teamId.Value);

    if (employeeId.HasValue)
        query = query.Where(l => l.EmployeeId == employeeId.Value);

    if (rangeStart.HasValue && rangeEnd.HasValue)
        query = query.Where(l => l.StartDate <= rangeEnd.Value && l.EndDate >= rangeStart.Value);

    if (!string.IsNullOrWhiteSpace(status))
        query = query.Where(l => l.Status == status.Trim());

    var leaves = await query
        .OrderBy(l => l.StartDate)
        .ThenBy(l => l.Employee!.FullName)
        .ToListAsync();

    var conflicts = ConflictService.ComputeConflicts(leaves, rangeStart, rangeEnd);

    return Results.Ok(new
    {
        leaves = leaves.Select(ToLeaveDto).ToList(),
        conflicts
    });
});

app.MapPost("/api/leaves", async (CreateLeaveRequest req, AppDbContext db) =>
{
    var emp = await db.Employees.Include(e => e.Team).FirstOrDefaultAsync(e => e.Id == req.EmployeeId && e.IsActive);
    if (emp is null)
        return Results.BadRequest(new { error = "Geçerli bir personel seçilmelidir." });

    if (req.EndDate < req.StartDate)
        return Results.BadRequest(new { error = "Bitiş tarihi, başlangıç tarihinden önce olamaz." });

    var dayCount = req.EndDate.DayNumber - req.StartDate.DayNumber + 1;
    if (dayCount > 60)
        return Results.BadRequest(new { error = "Tek seferde en fazla 60 günlük izin talebi oluşturulabilir." });

    // Aynı personelin aynı tarihlerde çakışan aktif izni varsa engelle
    var selfOverlap = await db.LeaveRequests.AnyAsync(l =>
        l.EmployeeId == req.EmployeeId &&
        l.Status != "Reddedildi" &&
        l.StartDate <= req.EndDate &&
        l.EndDate >= req.StartDate);

    if (selfOverlap)
        return Results.Conflict(new { error = "Seçilen tarih aralığında bu personelin zaten aktif bir izin kaydı bulunuyor." });

    var leave = new LeaveRequest
    {
        EmployeeId = emp.Id,
        StartDate = req.StartDate,
        EndDate = req.EndDate,
        LeaveType = string.IsNullOrWhiteSpace(req.LeaveType) ? "Yıllık İzin" : req.LeaveType.Trim(),
        Note = req.Note?.Trim() ?? "",
        Status = "Beklemede"
    };

    db.LeaveRequests.Add(leave);
    await db.SaveChangesAsync();

    // Ekip içindeki çakışmaları hesapla (talep kaydedilir, ama kullanıcıya ve admin panele uyarı dönülür)
    var teamLeaves = await db.LeaveRequests
        .Include(l => l.Employee!)
        .ThenInclude(e => e.Team)
        .Where(l => l.Employee!.TeamId == emp.TeamId &&
                    l.Status != "Reddedildi" &&
                    l.StartDate <= req.EndDate &&
                    l.EndDate >= req.StartDate)
        .ToListAsync();

    var conflicts = ConflictService.ComputeConflicts(teamLeaves, req.StartDate, req.EndDate);
    leave.Employee = emp;

    return Results.Created($"/api/leaves/{leave.Id}", new CreateLeaveResponse(ToLeaveDto(leave), conflicts));
});

app.MapPut("/api/leaves/{id:int}", async (int id, UpdateLeaveRequest req, AppDbContext db) =>
{
    var leave = await db.LeaveRequests
        .Include(l => l.Employee!)
        .ThenInclude(e => e.Team)
        .FirstOrDefaultAsync(l => l.Id == id);

    if (leave is null) return Results.NotFound(new { error = "İzin kaydı bulunamadı." });

    if (req.EndDate < req.StartDate)
        return Results.BadRequest(new { error = "Bitiş tarihi, başlangıç tarihinden önce olamaz." });

    var allowedStatuses = new[] { "Beklemede", "Onaylandı", "Reddedildi" };
    if (!string.IsNullOrWhiteSpace(req.Status) && !allowedStatuses.Contains(req.Status.Trim()))
        return Results.BadRequest(new { error = "Geçersiz izin durumu." });

    leave.StartDate = req.StartDate;
    leave.EndDate = req.EndDate;
    if (!string.IsNullOrWhiteSpace(req.LeaveType)) leave.LeaveType = req.LeaveType.Trim();
    if (req.Note is not null) leave.Note = req.Note.Trim();
    if (!string.IsNullOrWhiteSpace(req.Status)) leave.Status = req.Status.Trim();

    await db.SaveChangesAsync();
    return Results.Ok(ToLeaveDto(leave));
});

app.MapPatch("/api/leaves/{id:int}/status", async (int id, UpdateLeaveStatusRequest req, AppDbContext db) =>
{
    var allowedStatuses = new[] { "Beklemede", "Onaylandı", "Reddedildi" };
    var status = req.Status?.Trim() ?? "";
    if (!allowedStatuses.Contains(status))
        return Results.BadRequest(new { error = "Durum sadece Beklemede, Onaylandı veya Reddedildi olabilir." });

    var leave = await db.LeaveRequests
        .Include(l => l.Employee!)
        .ThenInclude(e => e.Team)
        .FirstOrDefaultAsync(l => l.Id == id);

    if (leave is null) return Results.NotFound(new { error = "İzin kaydı bulunamadı." });

    leave.Status = status;
    await db.SaveChangesAsync();
    return Results.Ok(ToLeaveDto(leave));
});

app.MapDelete("/api/leaves/{id:int}", async (int id, AppDbContext db) =>
{
    var leave = await db.LeaveRequests.FindAsync(id);
    if (leave is null) return Results.NotFound(new { error = "İzin kaydı bulunamadı." });

    db.LeaveRequests.Remove(leave);
    await db.SaveChangesAsync();
    return Results.Ok(new { message = "İzin kaydı silindi." });
});

// --- ÇAKIŞMA ÖZETİ ---
app.MapGet("/api/conflicts", async (int? teamId, string? month, AppDbContext db) =>
{
    var (rangeStart, rangeEnd) = ParseMonthRange(month);

    var query = db.LeaveRequests
        .Include(l => l.Employee!)
        .ThenInclude(e => e.Team)
        .Where(l => l.Status != "Reddedildi")
        .AsQueryable();

    if (teamId.HasValue)
        query = query.Where(l => l.Employee!.TeamId == teamId.Value);

    if (rangeStart.HasValue && rangeEnd.HasValue)
        query = query.Where(l => l.StartDate <= rangeEnd.Value && l.EndDate >= rangeStart.Value);

    var leaves = await query.ToListAsync();
    var conflicts = ConflictService.ComputeConflicts(leaves, rangeStart, rangeEnd);

    return Results.Ok(conflicts);
});

// --- CSV / EXCEL DIŞA AKTARMA ---
app.MapGet("/api/export/leaves.csv", async (int? teamId, string? month, AppDbContext db) =>
{
    var (rangeStart, rangeEnd) = ParseMonthRange(month);

    var query = db.LeaveRequests
        .Include(l => l.Employee!)
        .ThenInclude(e => e.Team)
        .AsQueryable();

    if (teamId.HasValue)
        query = query.Where(l => l.Employee!.TeamId == teamId.Value);

    if (rangeStart.HasValue && rangeEnd.HasValue)
        query = query.Where(l => l.StartDate <= rangeEnd.Value && l.EndDate >= rangeStart.Value);

    var leaves = await query
        .OrderBy(l => l.Employee!.Team!.Name)
        .ThenBy(l => l.StartDate)
        .ToListAsync();

    var sb = new StringBuilder();
    sb.AppendLine("Ekip;Personel;Unvan;Admin;Baslangic;Bitis;Gun;IzinTuru;Durum;Aciklama");

    static string Esc(string s) => "\"" + (s ?? "").Replace("\"", "\"\"") + "\"";

    foreach (var l in leaves)
    {
        var days = l.EndDate.DayNumber - l.StartDate.DayNumber + 1;
        sb.AppendLine(string.Join(";",
            Esc(l.Employee!.Team!.Name),
            Esc(l.Employee.FullName),
            Esc(l.Employee.Title),
            l.Employee.IsAdmin ? "Evet" : "Hayır",
            l.StartDate.ToString("yyyy-MM-dd"),
            l.EndDate.ToString("yyyy-MM-dd"),
            days.ToString(),
            Esc(l.LeaveType),
            Esc(l.Status),
            Esc(l.Note)
        ));
    }

    var utf8Bom = Encoding.UTF8.GetPreamble().Concat(Encoding.UTF8.GetBytes(sb.ToString())).ToArray();
    var fileName = $"personel-izinleri-{(string.IsNullOrWhiteSpace(month) ? "tumu" : month)}.csv";
    return Results.File(utf8Bom, "text/csv; charset=utf-8", fileName);
});

app.Run();
