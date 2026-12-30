import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'
import GlideSelect from '@/components/reactbits/GlideSelect'
import { Cover } from '@/components/cover'
import { Field } from '@/components/field'
import { FileButton } from '@/components/file-button'
import { ErrorState, PageLoader } from '@/components/states'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { useCreatorSession, useSaveSession, useUploadCover } from '@/features/queries'
import { errorCode, errorMessage, fieldErrors } from '@/lib/api'
import { CATEGORIES, timeZoneName, toLocalInput } from '@/lib/format'
import { GLIDE_THEME } from '@/lib/theme'
import type { Category, CreatorSession } from '@/lib/types'

const blank = () => {
  const start = new Date(Date.now() + 7 * 86_400_000)
  start.setHours(7, 0, 0, 0)
  return {
    title: '',
    summary: '',
    description: '',
    category: 'meditation' as Category,
    starts_at: toLocalInput(start.toISOString()),
    duration_minutes: '60',
    capacity: '20',
    price: '0',
    meeting_url: '',
  }
}

const fromSession = (session: CreatorSession): ReturnType<typeof blank> => ({
  title: session.title,
  summary: session.summary,
  description: session.description,
  category: session.category,
  starts_at: toLocalInput(session.starts_at),
  duration_minutes: String(session.duration_minutes),
  capacity: String(session.capacity),
  price: String(session.price_paise / 100),
  meeting_url: session.meeting_url,
})

function EditorForm({ session }: { session?: CreatorSession }) {
  const navigate = useNavigate()
  const [form, setForm] = useState(() => (session ? fromSession(session) : blank()))
  const [cover, setCover] = useState<{ file: File; url: string } | null>(null)
  const save = useSaveSession(session && String(session.id))
  const uploadCover = useUploadCover()
  const errors = fieldErrors(save.error)
  const busy = save.isPending || uploadCover.isPending
  const published = session?.status === 'published'

  useEffect(() => () => URL.revokeObjectURL(cover?.url ?? ''), [cover])

  const set = (name: keyof typeof form) => (event: { target: { value: string } }) =>
    setForm((current) => ({ ...current, [name]: event.target.value }))

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const { submitter } = event.nativeEvent as SubmitEvent
    const status = submitter?.getAttribute('value') === 'draft' ? 'draft' : 'published'
    let saved: CreatorSession
    try {
      saved = await save.mutateAsync({
        title: form.title,
        summary: form.summary,
        description: form.description,
        category: form.category,
        starts_at: new Date(form.starts_at).toISOString(),
        duration_minutes: Number(form.duration_minutes),
        capacity: Number(form.capacity),
        price_paise: Math.round(Number(form.price) * 100),
        meeting_url: form.meeting_url,
        status,
      })
    } catch {
      return // shown by the toast and beside the fields
    }
    try {
      if (cover) await uploadCover.mutateAsync({ id: saved.id, file: cover.file })
      toast.success(status === 'draft' ? 'Draft saved' : 'Session published')
    } catch (error) {
      toast.warning(`Session saved without its cover. ${errorMessage(error)}`)
    }
    navigate('/creator')
  }

  const preview = {
    cover_url: cover?.url ?? session?.cover_url ?? '',
    category: form.category,
    starts_at: form.starts_at || new Date().toISOString(),
  }

  return (
    <form onSubmit={submit} className="mt-8 grid gap-x-10 gap-y-8 lg:grid-cols-[1fr_20rem]">
      <div className="space-y-6">
        <Field id="title" label="Title" error={errors.title}>
          {(props) => (
            <Input
              {...props}
              required
              minLength={4}
              maxLength={120}
              value={form.title}
              onChange={set('title')}
              className="bg-card"
            />
          )}
        </Field>
        <Field
          id="summary"
          label="Summary"
          hint="One sentence, shown on the session card"
          error={errors.summary}
        >
          {(props) => (
            <Input
              {...props}
              required
              minLength={10}
              maxLength={200}
              value={form.summary}
              onChange={set('summary')}
              className="bg-card"
            />
          )}
        </Field>
        <Field
          id="description"
          label="Description"
          hint="What happens, who it suits and what to bring"
          error={errors.description}
        >
          {(props) => (
            <Textarea
              {...props}
              required
              minLength={20}
              maxLength={5000}
              rows={8}
              value={form.description}
              onChange={set('description')}
              className="bg-card"
            />
          )}
        </Field>
        <div className="grid gap-6 sm:grid-cols-2">
          <div className="space-y-2">
            <Label>Category</Label>
            <div>
              <GlideSelect
                className="max-sm:w-full max-sm:[&>button]:h-11 max-sm:[&>button]:w-full"
                ariaLabel="Category"
                {...GLIDE_THEME}
                value={form.category}
                onChange={(category) =>
                  setForm((current) => ({ ...current, category: category as Category }))
                }
                options={Object.entries(CATEGORIES).map(([value, label]) => ({ value, label }))}
              />
            </div>
          </div>
          <Field
            id="starts_at"
            label="Starts at"
            hint={`Your time zone, ${timeZoneName()}`}
            error={errors.starts_at}
          >
            {(props) => (
              <Input
                {...props}
                type="datetime-local"
                required
                min={toLocalInput(new Date().toISOString())}
                value={form.starts_at}
                onChange={set('starts_at')}
                className="bg-card"
              />
            )}
          </Field>
          <Field id="duration" label="Length in minutes" error={errors.duration_minutes}>
            {(props) => (
              <Input
                {...props}
                type="number"
                required
                min={15}
                max={480}
                value={form.duration_minutes}
                onChange={set('duration_minutes')}
                className="bg-card"
              />
            )}
          </Field>
          <Field id="capacity" label="Seats" error={errors.capacity}>
            {(props) => (
              <Input
                {...props}
                type="number"
                required
                min={Math.max(1, session?.seats_taken ?? 1)}
                max={1000}
                value={form.capacity}
                onChange={set('capacity')}
                className="bg-card"
              />
            )}
          </Field>
          <Field
            id="price"
            label="Price in rupees"
            hint="Use 0 for a free session"
            error={errors.price_paise}
          >
            {(props) => (
              <Input
                {...props}
                type="number"
                required
                min={0}
                max={100000}
                step="0.01"
                value={form.price}
                onChange={set('price')}
                className="bg-card"
              />
            )}
          </Field>
          <Field
            id="meeting_url"
            label="Meeting link"
            hint="Only confirmed guests can see it"
            error={errors.meeting_url}
          >
            {(props) => (
              <Input
                {...props}
                type="url"
                maxLength={500}
                placeholder="https://"
                value={form.meeting_url}
                onChange={set('meeting_url')}
                className="bg-card"
              />
            )}
          </Field>
        </div>
      </div>
      <aside className="self-start">
        <Cover session={preview} className="aspect-[16/10] rounded-xl" />
        <div className="mt-4">
          <FileButton
            disabled={busy}
            onFile={(file) => setCover({ file, url: URL.createObjectURL(file) })}
          >
            {preview.cover_url ? 'Replace cover' : 'Add a cover'}
          </FileButton>
        </div>
        <p className="mt-3 text-sm text-muted-foreground">
          JPEG, PNG or WebP, up to 5 MB. Without a cover we draw the sky at your start time.
        </p>
      </aside>
      <div className="flex gap-3 border-t pt-6 max-sm:flex-col lg:col-start-1">
        <Button type="submit" size="lg" value="published" disabled={busy}>
          {busy ? 'Saving' : published ? 'Save changes' : 'Publish session'}
        </Button>
        {!published && (
          <Button type="submit" size="lg" variant="outline" value="draft" disabled={busy}>
            Save as draft
          </Button>
        )}
      </div>
    </form>
  )
}

export default function SessionEditor() {
  const { id } = useParams()
  const { data, error, isLoading, refetch } = useCreatorSession(id)
  return (
    <div className="mx-auto max-w-6xl px-4 pt-10 sm:px-6">
      <Link to="/creator" className="text-muted-foreground hover:underline">
        Back to your sessions
      </Link>
      <h1 className="mt-2 font-display text-4xl">{id ? 'Edit session' : 'New session'}</h1>
      {isLoading ? (
        <PageLoader />
      ) : id && !data ? (
        <div className="mt-8">
          <ErrorState
            error={
              errorCode(error) === 'not_found' ? new Error('This session does not exist.') : error
            }
            onRetry={refetch}
          />
        </div>
      ) : (
        <EditorForm key={id ?? 'new'} session={data} />
      )}
    </div>
  )
}
