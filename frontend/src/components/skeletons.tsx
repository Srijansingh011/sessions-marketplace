import { Skeleton } from '@/components/ui/skeleton'

/** Each skeleton has the shape of what it stands in for, so nothing jumps when data arrives. */

const Loading = () => (
  <span role="status" className="sr-only">
    Loading
  </span>
)

export function CardGridSkeleton({ count = 6 }: { count?: number }) {
  return (
    <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
      <Loading />
      {Array.from({ length: count }, (_, index) => (
        <div key={index} className="overflow-hidden rounded-xl border bg-card">
          <Skeleton className="aspect-[16/10] rounded-none" />
          <div className="space-y-3 p-5">
            <Skeleton className="h-4 w-1/2" />
            <Skeleton className="h-6 w-4/5" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-2/3" />
            <div className="flex justify-between pt-6">
              <Skeleton className="h-4 w-1/3" />
              <Skeleton className="h-5 w-14" />
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

export function RowsSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div className="divide-y rounded-xl border bg-card">
      <Loading />
      {Array.from({ length: count }, (_, index) => (
        <div key={index} className="flex items-center gap-5 p-4 sm:p-5">
          <Skeleton className="hidden aspect-[4/3] w-28 shrink-0 sm:block" />
          <div className="flex-1 space-y-3">
            <Skeleton className="h-6 w-1/2" />
            <Skeleton className="h-4 w-2/3" />
            <Skeleton className="h-4 w-16" />
          </div>
          <Skeleton className="h-9 w-24" />
        </div>
      ))}
    </div>
  )
}

export function SessionSkeleton() {
  return (
    <div className="mx-auto max-w-6xl px-4 pt-8 sm:px-6">
      <Loading />
      <Skeleton className="aspect-[16/9] rounded-xl sm:aspect-[3/1]" />
      <div className="mt-8 grid gap-10 lg:grid-cols-[1fr_21rem]">
        <div className="space-y-4">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-12 w-3/4" />
          <Skeleton className="h-6 w-full max-w-xl" />
          <Skeleton className="mt-8 h-40 w-full" />
        </div>
        <Skeleton className="h-96 rounded-xl" />
      </div>
    </div>
  )
}

export function JourneySkeleton() {
  return (
    <div className="grid items-start gap-8 lg:grid-cols-[1fr_20rem]">
      <div className="space-y-8">
        <Skeleton className="h-28 rounded-xl" />
        <RowsSkeleton />
      </div>
      <Skeleton className="h-52 rounded-xl" />
    </div>
  )
}

export function BookingSkeleton() {
  return (
    <div className="mx-auto grid max-w-3xl justify-items-center gap-6 px-4 pt-14">
      <Loading />
      <Skeleton className="size-14 rounded-full" />
      <Skeleton className="h-10 w-72 max-w-full" />
      <Skeleton className="h-52 w-full max-w-md rounded-xl" />
      <Skeleton className="h-40 w-full rounded-xl" />
    </div>
  )
}
