import { useState, useCallback } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import api, { extractErrorMessage } from '../lib/api.js'

/**
 * Submit an exercise answer to a skill-specific endpoint and poll for feedback.
 *
 * API:
 *   submit(moduleType, exerciseId, payload)
 *     - writing:   { text }                        -> JSON POST /submissions/writing
 *     - reading:   { answers: [{question_id,answer}] } -> JSON POST /submissions/reading
 *     - listening: { answers: [...] }              -> JSON POST /submissions/listening
 *     - speaking:  { audio: Blob|File }            -> multipart POST /submissions/speaking
 *
 * Returns: { submit, submitting, status, submissionId, feedback, error, reset }
 */
export default function useSubmit() {
  const qc = useQueryClient()
  const [submitting, setSubmitting] = useState(false)
  const [status, setStatus] = useState('idle')
  const [submissionId, setSubmissionId] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [error, setError] = useState(null)

  const reset = useCallback(() => {
    setSubmitting(false)
    setStatus('idle')
    setSubmissionId(null)
    setFeedback(null)
    setError(null)
  }, [])

  const pollFeedback = useCallback(
    async (id) => {
      let attempts = 0
      const maxAttempts = 30
      while (attempts < maxAttempts) {
        try {
          const { data } = await api.get(`/submissions/${id}/feedback`)
          setStatus(data.status)
          setFeedback(data)
          qc.setQueryData(['submission-feedback', String(id)], data)
          if (data.status !== 'pending') {
            return data
          }
        } catch (err) {
          setError(extractErrorMessage(err))
          return null
        }
        attempts += 1
        // eslint-disable-next-line no-await-in-loop
        await new Promise((r) => setTimeout(r, 1500))
      }
      return null
    },
    [qc]
  )

  const submit = useCallback(
    async (moduleType, exerciseId, payload) => {
      setSubmitting(true)
      setError(null)
      setStatus('pending')
      try {
        let data
        if (moduleType === 'speaking') {
          const form = new FormData()
          form.append('exercise_id', String(exerciseId))
          if (payload?.audio) {
            const fname = payload.audio.name || 'audio.webm'
            form.append('audio', payload.audio, fname)
          }
          const resp = await api.post('/submissions/speaking', form, {
            headers: { 'Content-Type': 'multipart/form-data' },
          })
          data = resp.data
        } else if (moduleType === 'writing') {
          const resp = await api.post('/submissions/writing', {
            exercise_id: exerciseId,
            text: payload?.text || '',
          })
          data = resp.data
        } else if (moduleType === 'reading' || moduleType === 'listening') {
          const resp = await api.post(`/submissions/${moduleType}`, {
            exercise_id: exerciseId,
            answers: payload?.answers || [],
          })
          data = resp.data
        } else {
          throw new Error(`Unknown module type: ${moduleType}`)
        }

        const id = data.id || data.submission_id
        setSubmissionId(id)
        setStatus(data.status || 'pending')
        // Poll in background (do not await) so the caller can navigate away.
        pollFeedback(id)
        return { ...data, id }
      } catch (err) {
        setStatus('idle')
        setError(extractErrorMessage(err))
        throw err
      } finally {
        setSubmitting(false)
      }
    },
    [pollFeedback]
  )

  return { submit, submitting, status, submissionId, feedback, error, reset }
}
