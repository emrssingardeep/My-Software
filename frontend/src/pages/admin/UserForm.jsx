import React, { useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Box,
  Button,
  FormControl,
  FormErrorMessage,
  FormLabel,
  HStack,
  Icon,
  Input,
  Select,
  useToast,
  VStack,
} from '@chakra-ui/react'
import { Save } from 'lucide-react'
import api, { extractErrorMessage } from '../../lib/api.js'
import PageShell, { ErrorAlert, Loading } from '../../components/PageShell.jsx'

const ROLES = ['student', 'teacher', 'admin']

export default function UserForm() {
  const { id } = useParams()
  const isEdit = !!id
  const navigate = useNavigate()
  const qc = useQueryClient()
  const toast = useToast()

  const existingQ = useQuery({
    queryKey: ['admin-user', id],
    queryFn: async () => (await api.get(`/users/${id}`)).data,
    enabled: isEdit,
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: {
      username: '',
      email: '',
      full_name: '',
      password: '',
      role: 'student',
    },
  })

  useEffect(() => {
    if (isEdit && existingQ.data) {
      reset({
        username: existingQ.data.username || '',
        email: existingQ.data.email || '',
        full_name: existingQ.data.full_name || '',
        password: '',
        role: existingQ.data.role || 'student',
      })
    }
  }, [isEdit, existingQ.data, reset])

  const saveM = useMutation({
    mutationFn: async (values) => {
      const payload = { ...values }
      if (isEdit && !payload.password) delete payload.password
      if (isEdit) {
        delete payload.username
        return (await api.patch(`/users/${id}`, payload)).data
      }
      return (await api.post('/users', payload)).data
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['admin-users'] })
      toast({
        title: isEdit ? 'User updated' : 'User created',
        status: 'success',
        duration: 2000,
      })
      navigate('/admin/users')
    },
    onError: (err) => {
      toast({
        title: 'Save failed',
        description: extractErrorMessage(err),
        status: 'error',
      })
    },
  })

  return (
    <PageShell
      help={{
        title: isEdit ? 'Edit user' : 'Create a user',
        text:
          'Give the account a unique username, an email for notifications, and choose a role. The user can change their password after their first sign-in.',
      }}
    >
      <PageShell.Header title={isEdit ? 'Edit user' : 'New user'} />

      {isEdit && existingQ.isLoading ? (
        <Loading />
      ) : isEdit && existingQ.error ? (
        <ErrorAlert error={existingQ.error} title="Could not load user" />
      ) : (
        <Box
          as="form"
          onSubmit={handleSubmit((d) => saveM.mutate(d))}
          bg="white"
          p={6}
          rounded="lg"
          borderWidth="1px"
          borderColor="gray.200"
          maxW="md"
        >
          <VStack align="stretch" spacing={4}>
            <FormControl isInvalid={!!errors.username} isRequired={!isEdit}>
              <FormLabel>Username</FormLabel>
              <Input
                {...register('username', { required: isEdit ? false : 'Required' })}
                isReadOnly={isEdit}
              />
              <FormErrorMessage>{errors.username?.message}</FormErrorMessage>
            </FormControl>

            <FormControl isInvalid={!!errors.full_name}>
              <FormLabel>Full name</FormLabel>
              <Input {...register('full_name')} />
            </FormControl>

            <FormControl isInvalid={!!errors.email} isRequired>
              <FormLabel>Email</FormLabel>
              <Input
                type="email"
                {...register('email', {
                  required: 'Required',
                  pattern: { value: /.+@.+/, message: 'Invalid email' },
                })}
              />
              <FormErrorMessage>{errors.email?.message}</FormErrorMessage>
            </FormControl>

            <FormControl isInvalid={!!errors.password} isRequired={!isEdit}>
              <FormLabel>
                {isEdit ? 'New password (leave blank to keep existing)' : 'Initial password'}
              </FormLabel>
              <Input
                type="text"
                {...register('password', {
                  required: isEdit ? false : 'Required',
                  minLength: isEdit
                    ? undefined
                    : { value: 6, message: 'At least 6 characters' },
                })}
              />
              <FormErrorMessage>{errors.password?.message}</FormErrorMessage>
            </FormControl>

            <FormControl isRequired>
              <FormLabel>Role</FormLabel>
              <Select {...register('role', { required: true })}>
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </Select>
            </FormControl>

            {saveM.error ? <ErrorAlert error={extractErrorMessage(saveM.error)} /> : null}

            <HStack>
              <Button
                type="submit"
                colorScheme="blue"
                leftIcon={<Icon as={Save} boxSize={4} />}
                isLoading={saveM.isPending || isSubmitting}
                loadingText="Saving"
              >
                {isEdit ? 'Save changes' : 'Create user'}
              </Button>
              <Button variant="outline" onClick={() => navigate('/admin/users')}>
                Cancel
              </Button>
            </HStack>
          </VStack>
        </Box>
      )}
    </PageShell>
  )
}
