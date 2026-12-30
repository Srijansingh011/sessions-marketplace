import { useState } from 'react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'
import { Field } from '@/components/field'
import { FileButton } from '@/components/file-button'
import { InterestPicker } from '@/components/interest-picker'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { UserAvatar } from '@/components/user-avatar'
import { fieldErrors } from '@/lib/api'
import type { Me } from '@/lib/types'
import { useProfile } from './queries'

export function ProfileForm({ user }: { user: Me }) {
  const { update, avatar, becomeCreator } = useProfile()
  const [name, setName] = useState(user.name)
  const [bio, setBio] = useState(user.bio)
  const [interests, setInterests] = useState(user.interests)
  const errors = fieldErrors(update.error)
  return (
    <div className="grid gap-10 lg:grid-cols-[1fr_20rem]">
      <div className="max-w-xl">
        <div className="flex items-center gap-5">
          <UserAvatar user={user} className="size-20 text-2xl" />
          <div>
            <FileButton
              disabled={avatar.isPending}
              onFile={(file) =>
                avatar.mutate(file, { onSuccess: () => toast.success('Photo updated') })
              }
            >
              {avatar.isPending ? 'Uploading' : 'Change photo'}
            </FileButton>
            <p className="mt-2 text-sm text-muted-foreground">JPEG, PNG or WebP, up to 5 MB</p>
          </div>
        </div>
        <form
          className="mt-8 space-y-6"
          onSubmit={(event) => {
            event.preventDefault()
            update.mutate(
              { name, bio, interests: interests ?? undefined },
              { onSuccess: () => toast.success('Profile saved') },
            )
          }}
        >
          <Field id="name" label="Name" error={errors.name}>
            {(props) => (
              <Input
                {...props}
                value={name}
                required
                minLength={2}
                maxLength={120}
                autoComplete="name"
                className="bg-card"
                onChange={(event) => setName(event.target.value)}
              />
            )}
          </Field>
          <Field id="email" label="Email" hint="Comes from your sign-in provider">
            {(props) => <Input {...props} value={user.email} readOnly className="bg-muted" />}
          </Field>
          <Field id="bio" label="About you" hint="Shown on sessions you teach" error={errors.bio}>
            {(props) => (
              <Textarea
                {...props}
                value={bio}
                maxLength={500}
                rows={4}
                className="bg-card"
                onChange={(event) => setBio(event.target.value)}
              />
            )}
          </Field>
          <div>
            <p className="font-medium">Your interests</p>
            <p className="mt-1 mb-3 text-sm text-muted-foreground">
              Used to recommend sessions. Only you can see them.
            </p>
            <InterestPicker value={interests ?? []} onChange={setInterests} />
          </div>
          <Button type="submit" size="lg" className="max-sm:w-full" disabled={update.isPending}>
            {update.isPending ? 'Saving' : 'Save profile'}
          </Button>
        </form>
      </div>
      <aside className="self-start rounded-xl border bg-card p-6">
        {user.role === 'creator' ? (
          <>
            <h2 className="font-display text-2xl">You are a creator</h2>
            <p className="mt-2 text-muted-foreground">
              You can publish sessions and still book seats in other people's.
            </p>
            <Button asChild variant="outline" className="mt-5">
              <Link to="/creator">Open creator dashboard</Link>
            </Button>
          </>
        ) : (
          <>
            <h2 className="font-display text-2xl">Teach on Prahar</h2>
            <p className="mt-2 text-muted-foreground">
              Switch to a creator account to publish sessions and see who has booked. Your bookings
              stay as they are.
            </p>
            <Button
              variant="outline"
              className="mt-5"
              disabled={becomeCreator.isPending}
              onClick={() =>
                becomeCreator.mutate(undefined, {
                  onSuccess: () => toast.success('You can now create sessions'),
                })
              }
            >
              Become a creator
            </Button>
          </>
        )}
      </aside>
    </div>
  )
}
