using System.ComponentModel.DataAnnotations;

namespace PersonelIzinTakip.Models;

public class Team
{
    public int Id { get; set; }

    [Required, MaxLength(120)]
    public string Name { get; set; } = string.Empty;

    [MaxLength(20)]
    public string Color { get; set; } = "#2563eb";

    /// <summary>
    /// Aynı gün aynı ekipten izinli olabilecek maksimum kişi sayısı.
    /// Varsayılan 1: aynı gün 2 veya daha fazla kişi izin seçerse Admin Panelinde çakışma uyarısı verir.
    /// </summary>
    public int MaxConcurrentLeaves { get; set; } = 1;

    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

    public ICollection<Employee> Employees { get; set; } = new List<Employee>();
}

public class Employee
{
    public int Id { get; set; }

    [Required, MaxLength(150)]
    public string FullName { get; set; } = string.Empty;

    [MaxLength(120)]
    public string Title { get; set; } = string.Empty;

    public int TeamId { get; set; }
    public Team? Team { get; set; }

    /// <summary>
    /// Personelin admin/yönetici rolüne sahip olup olmadığını belirtir.
    /// </summary>
    public bool IsAdmin { get; set; }

    public bool IsActive { get; set; } = true;

    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

    public ICollection<LeaveRequest> LeaveRequests { get; set; } = new List<LeaveRequest>();
}

public class LeaveRequest
{
    public int Id { get; set; }

    public int EmployeeId { get; set; }
    public Employee? Employee { get; set; }

    public DateOnly StartDate { get; set; }
    public DateOnly EndDate { get; set; }

    [Required, MaxLength(60)]
    public string LeaveType { get; set; } = "Yıllık İzin";

    [MaxLength(500)]
    public string Note { get; set; } = string.Empty;

    /// <summary>
    /// Beklemede | Onaylandı | Reddedildi
    /// </summary>
    [Required, MaxLength(30)]
    public string Status { get; set; } = "Beklemede";

    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;
}
