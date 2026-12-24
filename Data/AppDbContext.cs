using Microsoft.EntityFrameworkCore;
using PersonelIzinTakip.Models;

namespace PersonelIzinTakip.Data;

public class AppDbContext : DbContext
{
    public AppDbContext(DbContextOptions<AppDbContext> options) : base(options) { }

    public DbSet<Team> Teams => Set<Team>();
    public DbSet<Employee> Employees => Set<Employee>();
    public DbSet<LeaveRequest> LeaveRequests => Set<LeaveRequest>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Team>(entity =>
        {
            entity.HasIndex(t => t.Name).IsUnique();
            entity.Property(t => t.MaxConcurrentLeaves).HasDefaultValue(1);
        });

        modelBuilder.Entity<Employee>(entity =>
        {
            entity.HasOne(e => e.Team)
                  .WithMany(t => t.Employees)
                  .HasForeignKey(e => e.TeamId)
                  .OnDelete(DeleteBehavior.Restrict);

            entity.HasIndex(e => new { e.TeamId, e.FullName });
        });

        modelBuilder.Entity<LeaveRequest>(entity =>
        {
            entity.HasOne(l => l.Employee)
                  .WithMany(e => e.LeaveRequests)
                  .HasForeignKey(l => l.EmployeeId)
                  .OnDelete(DeleteBehavior.Cascade);

            entity.HasIndex(l => new { l.StartDate, l.EndDate });
            entity.HasIndex(l => l.Status);
        });
    }
}
