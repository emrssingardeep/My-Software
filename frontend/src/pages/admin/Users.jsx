import React, { useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Badge,
  Box,
  Button,
  Flex,
  HStack,
  Icon,
  IconButton,
  Input,
  InputGroup,
  InputLeftElement,
  Link,
  Modal,
  ModalBody,
  ModalCloseButton,
  ModalContent,
  ModalFooter,
  ModalHeader,
  ModalOverlay,
  Select,
  Table,
  TableContainer,
  Tbody,
  Td,
  Text,
  Th,
  Thead,
  Tr,
  useDisclosure,
  useToast,
} from '@chakra-ui/react'
import { useForm } from 'react-hook-form'
import {
  Plus,
  KeyRound,
  UserX,
  UserCheck,
  Search,
  Upload,
} from 'lucide-react'
import api, { extractErrorMessage } from '../../lib/api.js'
import PageShell, { Loading, ErrorAlert } from '../../components/PageShell.jsx'

function ResetPasswordModal({ user, isOpen, onClose }) {
  const toast = useToast()
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm()

  const resetM = useMutation({
    mutationFn: async (values) =>
      api.patch(`/users/${user.id}`, { password: values.password }),
    onSuccess: () => {
      toast({ title: 'Password reset', status: 'success', duration: 2000 })
      reset()
      onClose()
    },
    onError: (err) => {
      toast({
        title: 'Could not reset password',
        description: extractErrorMessage(err),
        status: 'error',
      })
    },
  })

  return (
    <Modal isOpen={isOpen} onClose={onClose}>
      <ModalOverlay />
      <ModalContent>
        <ModalHeader>Reset password</ModalHeader>
        <ModalCloseButton />
        <ModalBody>
          <Text fontSize="sm" color="gray.600" mb={3}>
            Set a new password for <strong>{user?.username}</strong>.
          </Text>
          <form id="reset-pw" onSubmit={handleSubmit((d) => resetM.mutate(d))}>
            <Input
              type="text"
              placeholder="New password"
              {...register('password', {
                required: 'Required',
                minLength: { value: 6, message: 'At least 6 characters' },
              })}
            />
            {errors.password ? (
              <Text fontSize="xs" color="red.600" mt={1}>
                {errors.password.message}
              </Text>
            ) : null}
          </form>
        </ModalBody>
        <ModalFooter>
          <Button variant="outline" mr={3} onClick={onClose}>
            Cancel
          </Button>
          <Button
            type="submit"
            form="reset-pw"
            colorScheme="blue"
            isLoading={resetM.isPending}
          >
            Save
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  )
}

function BulkImportModal({ isOpen, onClose }) {
  const toast = useToast()
  const qc = useQueryClient()
  const [file, setFile] = useState(null)

  const bulkM = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error('Choose a CSV file.')
      const fd = new FormData()
      fd.append('file', file)
      return (
        await api.post('/users/bulk', fd, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      ).data
    },
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ['admin-users'] })
      toast({
        title: 'Imported',
        description: data?.imported ? `${data.imported} rows imported` : 'Done',
        status: 'success',
      })
      setFile(null)
      onClose()
    },
    onError: (err) => {
      toast({
        title: 'Import failed',
        description: extractErrorMessage(err),
        status: 'error',
      })
    },
  })

  const templateUrl =
    'data:text/csv;charset=utf-8,' +
    encodeURIComponent(
      'username,email,full_name,role,password\nalice,alice@example.com,Alice Doe,student,changeme\n'
    )

  return (
    <Modal isOpen={isOpen} onClose={onClose}>
      <ModalOverlay />
      <ModalContent>
        <ModalHeader>Bulk import users</ModalHeader>
        <ModalCloseButton />
        <ModalBody>
          <Text fontSize="sm" color="gray.600" mb={3}>
            Upload a CSV with columns: username, email, full_name, role, password.
          </Text>
          <Input
            type="file"
            accept=".csv,text/csv"
            p={1}
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
          <Link
            href={templateUrl}
            download="users-template.csv"
            color="blue.600"
            fontSize="xs"
            mt={2}
            display="inline-block"
          >
            Download template
          </Link>
          {bulkM.error ? (
            <Box mt={3}>
              <ErrorAlert error={extractErrorMessage(bulkM.error)} />
            </Box>
          ) : null}
        </ModalBody>
        <ModalFooter>
          <Button variant="outline" mr={3} onClick={onClose}>
            Cancel
          </Button>
          <Button
            colorScheme="blue"
            onClick={() => bulkM.mutate()}
            isLoading={bulkM.isPending}
            isDisabled={!file}
          >
            Import
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  )
}

export default function AdminUsers() {
  const qc = useQueryClient()
  const toast = useToast()
  const [search, setSearch] = useState('')
  const [role, setRole] = useState('')
  const [page, setPage] = useState(1)
  const pageSize = 25
  const [resetTarget, setResetTarget] = useState(null)
  const resetModal = useDisclosure()
  const bulkModal = useDisclosure()

  const { data, isLoading, error } = useQuery({
    queryKey: ['admin-users', search, role, page],
    queryFn: async () =>
      (
        await api.get('/users', {
          params: {
            search: search || undefined,
            role: role || undefined,
            page,
            page_size: pageSize,
          },
        })
      ).data,
  })

  const items = Array.isArray(data?.items) ? data.items : Array.isArray(data) ? data : []
  const total = data?.total ?? items.length

  const deactivateM = useMutation({
    mutationFn: async (id) => api.post(`/users/${id}/deactivate`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['admin-users'] })
      toast({ title: 'User deactivated', status: 'success', duration: 2000 })
    },
    onError: (err) => {
      toast({
        title: 'Could not deactivate',
        description: extractErrorMessage(err),
        status: 'error',
      })
    },
  })

  const activateM = useMutation({
    mutationFn: async (id) => api.patch(`/users/${id}`, { is_active: true }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['admin-users'] })
      toast({ title: 'User activated', status: 'success', duration: 2000 })
    },
    onError: (err) => {
      toast({
        title: 'Could not activate',
        description: extractErrorMessage(err),
        status: 'error',
      })
    },
  })

  const openReset = (u) => {
    setResetTarget(u)
    resetModal.onOpen()
  }

  return (
    <PageShell
      help={{
        title: 'User management',
        text:
          'Create, deactivate, or reset passwords for any account. Deactivating prevents sign-in but keeps history.',
      }}
    >
      <PageShell.Header
        title="Users"
        subtitle="All accounts on this instance."
        actions={
          <>
            <Button
              variant="outline"
              leftIcon={<Icon as={Upload} boxSize={4} />}
              onClick={bulkModal.onOpen}
            >
              Bulk import
            </Button>
            <Button
              as={RouterLink}
              to="/admin/users/new"
              colorScheme="blue"
              leftIcon={<Icon as={Plus} boxSize={4} />}
            >
              New user
            </Button>
          </>
        }
      />

      <HStack bg="white" p={3} rounded="lg" borderWidth="1px" borderColor="gray.200" spacing={2}>
        <InputGroup maxW="sm">
          <InputLeftElement pointerEvents="none">
            <Icon as={Search} boxSize={4} color="gray.400" />
          </InputLeftElement>
          <Input
            placeholder="Search by username, name, or email"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
          />
        </InputGroup>
        <Select
          maxW="44"
          value={role}
          onChange={(e) => {
            setRole(e.target.value)
            setPage(1)
          }}
          placeholder="All roles"
        >
          <option value="student">Student</option>
          <option value="teacher">Teacher</option>
          <option value="admin">Admin</option>
        </Select>
      </HStack>

      {isLoading ? (
        <Loading />
      ) : error ? (
        <ErrorAlert error={error} title="Could not load users" />
      ) : items.length ? (
        <>
          <Box bg="white" rounded="lg" borderWidth="1px" borderColor="gray.200" overflow="hidden">
            <TableContainer>
              <Table size="sm">
                <Thead bg="gray.50">
                  <Tr>
                    <Th>Username</Th>
                    <Th>Full name</Th>
                    <Th>Email</Th>
                    <Th>Role</Th>
                    <Th>Status</Th>
                    <Th textAlign="right">Actions</Th>
                  </Tr>
                </Thead>
                <Tbody>
                  {items.map((u) => (
                    <Tr key={u.id} _hover={{ bg: 'gray.50' }}>
                      <Td fontWeight="medium">{u.username}</Td>
                      <Td>{u.full_name || '-'}</Td>
                      <Td color="gray.600">{u.email || '-'}</Td>
                      <Td textTransform="capitalize">{u.role}</Td>
                      <Td>
                        {u.is_active ? (
                          <Badge colorScheme="green">
                            <HStack spacing={1}>
                              <Icon as={UserCheck} boxSize={3} />
                              <Text>Active</Text>
                            </HStack>
                          </Badge>
                        ) : (
                          <Badge colorScheme="gray">
                            <HStack spacing={1}>
                              <Icon as={UserX} boxSize={3} />
                              <Text>Inactive</Text>
                            </HStack>
                          </Badge>
                        )}
                      </Td>
                      <Td textAlign="right">
                        <HStack spacing={2} justify="flex-end">
                          <Button
                            size="xs"
                            variant="outline"
                            leftIcon={<Icon as={KeyRound} boxSize={3} />}
                            onClick={() => openReset(u)}
                          >
                            Reset
                          </Button>
                          <Button
                            size="xs"
                            as={RouterLink}
                            to={`/admin/users/${u.id}/edit`}
                            variant="outline"
                          >
                            Edit
                          </Button>
                          {u.is_active ? (
                            <IconButton
                              size="xs"
                              colorScheme="red"
                              variant="outline"
                              icon={<Icon as={UserX} boxSize={3} />}
                              aria-label="Deactivate"
                              onClick={() => {
                                if (window.confirm(`Deactivate ${u.username}?`)) {
                                  deactivateM.mutate(u.id)
                                }
                              }}
                              isLoading={
                                deactivateM.isPending && deactivateM.variables === u.id
                              }
                            />
                          ) : (
                            <IconButton
                              size="xs"
                              colorScheme="green"
                              variant="outline"
                              icon={<Icon as={UserCheck} boxSize={3} />}
                              aria-label="Activate"
                              onClick={() => activateM.mutate(u.id)}
                              isLoading={
                                activateM.isPending && activateM.variables === u.id
                              }
                            />
                          )}
                        </HStack>
                      </Td>
                    </Tr>
                  ))}
                </Tbody>
              </Table>
            </TableContainer>
          </Box>
          <Flex justify="space-between" align="center">
            <Text fontSize="xs" color="gray.500">
              Showing {items.length} of {total}
            </Text>
            <HStack>
              <Button
                size="sm"
                variant="outline"
                isDisabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </Button>
              <Text fontSize="sm">Page {page}</Text>
              <Button
                size="sm"
                variant="outline"
                isDisabled={items.length < pageSize}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </HStack>
          </Flex>
        </>
      ) : (
        <Box bg="white" p={6} rounded="lg" borderWidth="1px" borderColor="gray.200">
          <Text fontSize="sm" color="gray.500">
            No users match this filter.
          </Text>
        </Box>
      )}

      {resetTarget ? (
        <ResetPasswordModal
          user={resetTarget}
          isOpen={resetModal.isOpen}
          onClose={() => {
            resetModal.onClose()
            setResetTarget(null)
          }}
        />
      ) : null}

      <BulkImportModal isOpen={bulkModal.isOpen} onClose={bulkModal.onClose} />
    </PageShell>
  )
}
