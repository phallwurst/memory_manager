from unittest import TestCase
from memory_manager import (
    MemoryManager,
    MemoryBlock,
    InsufficientMemoryException,
    MemoryBlockNotAvailableException,
    MemoryBlockSizeExceededException,
    NoDataToWriteException,
)


class MemoryManagerTestCase(TestCase):
    def test_initialization(self):
        """Test initializing the memory manager with a small buffer"""

        mm = MemoryManager(1)  # 1 byte buffer
        self.assertEqual(mm.buffer_size, 1)
        self.assertEqual(mm.bytes_allocated, 0)

    def test_allocate_block(self):
        """Test allocating a memory block"""

        mm = MemoryManager(10)  # 10 byte buffer
        block = mm.alloc(5)

        self.assertIsInstance(block, MemoryBlock)
        self.assertEqual(block.start, 0)
        self.assertEqual(block.size, 5)
        self.assertEqual(block.total_size, 5)
        self.assertTrue(block.root)
        self.assertIsNone(block.next_id)

    def test_allocating_blocks_fails_when_insufficient_memory(self):
        """Test that allocating more memory than available raises an error. Also tests allocating the entire buffer as one block"""

        mm = MemoryManager(5)  # 5 byte buffer
        mm.alloc(5)  # Allocate all available memory

        # breakpoint()

        with self.assertRaises(InsufficientMemoryException):
            mm.alloc(1)  # Attempt to allocate more should fail

    def test_free_allocated_block(self):
        """Test freeing an allocated memory block"""

        mm = MemoryManager(10)  # 10 byte buffer
        block = mm.alloc(5)

        self.assertEqual(mm.bytes_allocated, 5)

        mm.free(block)

        self.assertEqual(mm.bytes_allocated, 0)
        self.assertEqual(mm.bytes_allocated, 0)
        self.assertEqual(len(mm.stored_blocks), 0)
        self.assertEqual(len(mm.stored_block_ids_by_start), 0)

        with self.assertRaises(MemoryBlockNotAvailableException):
            mm.write(block, "nope")  # Attempt to write to freed block should fail

        with self.assertRaises(MemoryBlockNotAvailableException):
            mm.read(block)  # Attempt to read from freed block should fail

    def test_write_to_and_read_from_contiguous_block(self):
        """Test writing data to an allocated memory block"""

        mm = MemoryManager(10)  # 10 byte buffer
        block = mm.alloc(10)

        data_to_write = 'helloworld'
        mm.write(block, data_to_write)

        self.assertEqual(data_to_write, ''.join(mm.buffer))

        read_data = mm.read(block)
        self.assertEqual(read_data, data_to_write)

    def test_writing_more_data_than_block_size_fails(self):
        """Test that writing more data than the block size raises an error"""

        mm = MemoryManager(10)  # 10 byte buffer
        block = mm.alloc(5)

        data_to_write = 'helloworld'

        with self.assertRaises(MemoryBlockSizeExceededException):
            mm.write(block, data_to_write)  # Attempt to write too much data should fail

    def test_write_and_read_less_data_than_block_size(self):
        """Test writing less data than the block size"""

        mm = MemoryManager(10)  # 10 byte buffer
        block = mm.alloc(10)

        data_to_write = 'hello'
        mm.write(block, data_to_write)

        self.assertEqual(data_to_write, ''.join(mm.buffer[0:5]))
        self.assertEqual([None] * 5, mm.buffer[5:10])  # Remaining buffer should be unchanged

        read_data = mm.read(block)
        self.assertEqual(read_data, data_to_write)

    def test_write_to_and_read_from_non_contiguous_block(self):
        """Test writing data to a non-contiguous memory block. Also tests overwriting data in the buffer which is left from a freed block."""

        mm = MemoryManager(20)

        block1 = mm.alloc(5)
        block2 = mm.alloc(5)

        self.assertEqual(block2.start, 5)

        mm.write(block1, 'later')
        mm.write(block2, 'world')

        mm.free(block1)

        block3 = mm.alloc(15)

        self.assertEqual(block3.start, 0)  # Should reuse freed space
        self.assertEqual(block3.size, 5)
        self.assertEqual(mm.stored_blocks[block3.next_id].size, 10)
        self.assertEqual(block3.total_size, 15)

        mm.write(block3, 'helloagain')

        self.assertEqual('helloworldagain', ''.join(mm.buffer[0:15]))

        self.assertEqual(mm.read(block3), 'helloagain')

    def test_initializing_memory_manager_with_invalid_buffer_size_fails(self):
        """Test that initializing the memory manager with invalid buffer size raises ValueError"""

        with self.assertRaises(ValueError):
            MemoryManager(-1)  # Negative size

        with self.assertRaises(ValueError):
            MemoryManager(0)  # Zero size

        with self.assertRaises(ValueError):
            MemoryManager("ten")  # Non-integer size

    def test_allocating_block_of_size_zero_fails(self):
        """Test that allocating a memory block of size zero raises ValueError"""

        mm = MemoryManager(10)

        with self.assertRaises(ValueError):
            mm.alloc(0)  # Zero size

        with self.assertRaises(ValueError):
            mm.alloc(-5)  # Negative size

        with self.assertRaises(ValueError):
            MemoryManager("ten")  # Non-integer size

    def test_writing_no_data_fails(self):
        """Test that writing no data raises ValueError"""

        mm = MemoryManager(10)
        block = mm.alloc(5)

        with self.assertRaises(NoDataToWriteException):
            mm.write(block, "")  # Empty string

    def test_many_chained_memory_blocks(self):
        """Test allocating, writing to, and reading from many chained memory blocks"""

        mm = MemoryManager(10)

        block1 = mm.alloc(1)
        block2 = mm.alloc(1)
        block3 = mm.alloc(1)
        block4 = mm.alloc(1)
        block5 = mm.alloc(1)
        block6 = mm.alloc(1)
        block7 = mm.alloc(1)
        block8 = mm.alloc(1)
        block9 = mm.alloc(1)
        block10 = mm.alloc(1)

        mm.write(block1, 'x')
        mm.write(block2, 'x')
        mm.write(block3, 'x')
        mm.write(block4, 'x')
        mm.write(block5, 'x')
        mm.write(block6, 'x')
        mm.write(block7, 'x')
        mm.write(block8, 'x')
        mm.write(block9, 'x')
        mm.write(block10, 'x')

        mm.free(block2)
        mm.free(block4)
        mm.free(block6)
        mm.free(block8)
        mm.free(block10)

        block11 = mm.alloc(5)

        mm.write(block11, 'yyyyy')

        # there should still be 10 allocated blocks because block11 is a chain of 5 blocks with size 1
        self.assertEqual(mm.bytes_allocated, 10)
        self.assertEqual(len(mm.stored_blocks), 10)

        block11_2 = mm.stored_blocks.get(block11.next_id, None)
        self.assertIsNotNone(block11_2)
        block11_3 = mm.stored_blocks.get(block11_2.next_id, None)
        self.assertIsNotNone(block11_3)
        block11_4 = mm.stored_blocks.get(block11_3.next_id, None)
        self.assertIsNotNone(block11_4)
        block11_5 = mm.stored_blocks.get(block11_4.next_id, None)
        self.assertIsNotNone(block11_5)
        self.assertIsNone(block11_5.next_id)

        self.assertEqual('xyxyxyxyxy', ''.join(mm.buffer))

    def test_free_chained_blocks(self):
        """Test freeing a chain of memory blocks"""

        mm = MemoryManager(10)

        block1 = mm.alloc(3)
        mm.alloc(4)

        mm.free(block1)

        block3 = mm.alloc(6)

        # block3 is a chain of two blocks
        self.assertEqual(len(mm.stored_blocks), 3)

        mm.free(block3)

        # both blocks required by the chain for block3 should be gone
        self.assertEqual(len(mm.stored_blocks), 1)
