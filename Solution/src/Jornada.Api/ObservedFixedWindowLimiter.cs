using System.Threading.RateLimiting;

namespace Jornada.Api;

/// <summary>As duas camadas anunciam o tempo restante da mesma janela que protege a cota.</summary>
internal sealed class ObservedFixedWindowLimiter(int limit, TimeProvider clock) : RateLimiter
{
    private static readonly TimeSpan Window = TimeSpan.FromMinutes(1);
    private readonly object sync = new();
    private long start = clock.GetTimestamp();
    private int used;

    public override TimeSpan? IdleDuration
    {
        get
        {
            lock (sync)
            {
                var elapsed = clock.GetElapsedTime(start);
                if (used == 0) return elapsed;
                return elapsed >= Window ? elapsed - Window : null;
            }
        }
    }

    public override RateLimiterStatistics? GetStatistics() => null;

    protected override RateLimitLease AttemptAcquireCore(int permitCount)
    {
        lock (sync)
        {
            var now = clock.GetTimestamp();
            var elapsed = clock.GetElapsedTime(start, now);
            if (elapsed >= Window)
            {
                start = now;
                elapsed = TimeSpan.Zero;
                used = 0;
            }

            if (permitCount > limit - used || used == limit)
                return new WindowLease(Window - elapsed);

            used += permitCount;
            return WindowLease.Accepted;
        }
    }

    protected override ValueTask<RateLimitLease> AcquireAsyncCore(int permitCount, CancellationToken cancellationToken)
        => ValueTask.FromResult(AttemptAcquireCore(permitCount));

    private sealed class WindowLease(TimeSpan? remaining) : RateLimitLease
    {
        internal static readonly WindowLease Accepted = new(null);
        public override bool IsAcquired => remaining is null;
        public override IEnumerable<string> MetadataNames => IsAcquired ? [] : [MetadataName.RetryAfter.Name];

        public override bool TryGetMetadata(string metadataName, out object? metadata)
        {
            metadata = metadataName == MetadataName.RetryAfter.Name ? remaining : null;
            return metadata is not null;
        }
    }
}
